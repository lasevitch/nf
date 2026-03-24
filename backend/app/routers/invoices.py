from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Query, BackgroundTasks
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from typing import Optional
import io
import logging

from app.database import get_db
from app.models.invoice import Invoice, InvoiceItem, InvoiceStatus
from app.models.store import Store
from app.models.user import User
from app.schemas.invoice import InvoiceOut, InvoiceSummary, EmailFetchRequest, ValidationRequest
from app.core.auth import get_current_user, require_admin, get_accessible_cnpjs
from app.services.xml_parser import parse_nfe_xml
from app.services.validator import validate_invoice, build_invoice_from_parsed
from app.services.email_service import fetch_xml_attachments

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/invoices", tags=["invoices"])


def _apply_cnpj_filter(query, current_user: User):
    cnpjs = get_accessible_cnpjs(current_user)
    if cnpjs is not None:  # None = admin (sem filtro)
        query = query.filter(Invoice.destinatario_cnpj.in_(cnpjs))
    return query


@router.get("/", response_model=list[InvoiceSummary])
def list_invoices(
    status: Optional[InvoiceStatus] = None,
    cnpj: Optional[str] = None,
    skip: int = 0,
    limit: int = 100,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(Invoice)
    q = _apply_cnpj_filter(q, current_user)
    if status:
        q = q.filter(Invoice.status == status)
    if cnpj:
        q = q.filter(Invoice.destinatario_cnpj == cnpj)
    return q.order_by(Invoice.data_emissao.desc()).offset(skip).limit(limit).all()


@router.get("/stats")
def invoice_stats(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(Invoice)
    q = _apply_cnpj_filter(q, current_user)
    total = q.count()
    divergences = q.filter(Invoice.tem_divergencia_preco == True).count()
    prazo_issues = q.filter(Invoice.tem_divergencia_prazo == True).count()
    pending = q.filter(Invoice.status == InvoiceStatus.PENDING).count()

    total_divergence_value = 0.0
    for inv in q.filter(Invoice.tem_divergencia_preco == True):
        for item in inv.items:
            if item.tem_divergencia:
                total_divergence_value += item.divergencia_total or 0

    return {
        "total": total,
        "divergencias_preco": divergences,
        "divergencias_prazo": prazo_issues,
        "pendentes": pending,
        "valor_total_divergencia": round(total_divergence_value, 2),
    }


@router.get("/{invoice_id}", response_model=InvoiceOut)
def get_invoice(
    invoice_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(Invoice).filter(Invoice.id == invoice_id)
    q = _apply_cnpj_filter(q, current_user)
    inv = q.first()
    if not inv:
        raise HTTPException(status_code=404, detail="Nota fiscal não encontrada")
    return inv


@router.post("/upload-xml", response_model=InvoiceOut)
async def upload_xml(
    file: UploadFile = File(...),
    colecao: Optional[str] = Query(None),
    group_name: str = Query("default"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Upload manual de XML de NF-e."""
    xml_bytes = await file.read()
    try:
        parsed = parse_nfe_xml(xml_bytes)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    # Verificar acesso ao CNPJ
    cnpjs = get_accessible_cnpjs(current_user)
    if cnpjs is not None and parsed.destinatario_cnpj not in cnpjs:
        raise HTTPException(status_code=403, detail="CNPJ da NF não pertence ao seu acesso")

    # Verificar duplicata
    existing = db.query(Invoice).filter(Invoice.chave_acesso == parsed.chave_acesso).first()
    if existing:
        raise HTTPException(status_code=409, detail=f"NF já importada (ID: {existing.id})")

    inv_data = build_invoice_from_parsed(parsed)
    inv_data["xml_content"] = xml_bytes.decode("utf-8", errors="replace")
    invoice = Invoice(**inv_data)
    db.add(invoice)
    db.flush()

    # Adicionar itens
    for item in parsed.items:
        db.add(InvoiceItem(
            invoice_id=invoice.id,
            numero_item=item.numero_item,
            sku=item.sku,
            descricao=item.descricao,
            ncm=item.ncm,
            quantidade=item.quantidade,
            unidade=item.unidade,
            preco_unitario_nf=item.preco_unitario,
            valor_total_item=item.valor_total,
            desconto_item=item.desconto,
        ))

    db.commit()
    db.refresh(invoice)

    if colecao:
        invoice = validate_invoice(db, invoice, colecao, group_name)

    return invoice


@router.post("/{invoice_id}/validate", response_model=InvoiceOut)
def validate_invoice_endpoint(
    invoice_id: int,
    payload: ValidationRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Executa ou re-executa a validação de uma NF contra a tabela de preços."""
    q = db.query(Invoice).filter(Invoice.id == invoice_id)
    q = _apply_cnpj_filter(q, current_user)
    invoice = q.first()
    if not invoice:
        raise HTTPException(status_code=404, detail="Nota fiscal não encontrada")
    return validate_invoice(db, invoice, payload.colecao, payload.group_name)


@router.post("/fetch-from-email", response_model=dict)
def fetch_from_email(
    payload: EmailFetchRequest,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """
    Busca XMLs de NF-e diretamente do e-mail de auditoria via IMAP.
    Processa em background e retorna imediatamente.
    """
    background_tasks.add_task(
        _process_email_xmls,
        days_back=payload.days_back,
        colecao=payload.colecao,
        db_url=str(db.bind.url),
    )
    return {"message": f"Busca de e-mails iniciada (últimos {payload.days_back} dias)", "status": "processing"}


def _process_email_xmls(days_back: int, colecao: Optional[str], db_url: str):
    """Task de background para processar XMLs do e-mail."""
    from app.database import SessionLocal
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker

    db = SessionLocal()
    try:
        attachments = fetch_xml_attachments(days_back=days_back)
        processed = 0
        errors = 0

        # Buscar UIDs já processados
        existing_uids = {r[0] for r in db.query(Invoice.email_uid).filter(Invoice.email_uid != None).all()}

        for att in attachments:
            if att.email_uid in existing_uids:
                continue
            if not att.filename.lower().endswith(".xml"):
                continue

            try:
                parsed = parse_nfe_xml(att.content)
                if db.query(Invoice).filter(Invoice.chave_acesso == parsed.chave_acesso).first():
                    continue

                inv_data = build_invoice_from_parsed(parsed, email_uid=att.email_uid)
                inv_data["xml_content"] = att.content.decode("utf-8", errors="replace")
                inv_data["email_received_at"] = att.email_date
                invoice = Invoice(**inv_data)
                db.add(invoice)
                db.flush()

                for item in parsed.items:
                    db.add(InvoiceItem(
                        invoice_id=invoice.id,
                        numero_item=item.numero_item,
                        sku=item.sku,
                        descricao=item.descricao,
                        ncm=item.ncm,
                        quantidade=item.quantidade,
                        unidade=item.unidade,
                        preco_unitario_nf=item.preco_unitario,
                        valor_total_item=item.valor_total,
                        desconto_item=item.desconto,
                    ))

                db.commit()
                db.refresh(invoice)

                if colecao:
                    validate_invoice(db, invoice, colecao)

                processed += 1

            except Exception as e:
                logger.error(f"Erro ao processar XML {att.filename}: {e}")
                db.rollback()
                errors += 1

        logger.info(f"E-mails processados: {processed} novas NFs, {errors} erros")

    finally:
        db.close()


@router.delete("/{invoice_id}", dependencies=[Depends(require_admin)])
def delete_invoice(invoice_id: int, db: Session = Depends(get_db)):
    inv = db.query(Invoice).filter(Invoice.id == invoice_id).first()
    if not inv:
        raise HTTPException(status_code=404, detail="Nota fiscal não encontrada")
    db.delete(inv)
    db.commit()
    return {"ok": True}
