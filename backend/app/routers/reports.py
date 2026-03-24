from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile, File
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from typing import Optional, List
import io
import logging

from app.database import get_db
from app.models.invoice import Invoice, InvoiceStatus
from app.models.store import Store
from app.models.user import User, UserRole
from app.core.auth import get_current_user, require_admin, get_accessible_cnpjs
from app.services.pdf_generator import generate_audit_report, generate_store_arrival_report
from app.services.email_sender import send_audit_report, send_store_arrival_report
from app.services.catalog_parser import parse_catalog_pdf

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/reports", tags=["reports"])


@router.get("/audit-pdf")
def download_audit_report(
    cnpj: Optional[str] = Query(None),
    status: Optional[InvoiceStatus] = Query(None),
    colecao: Optional[str] = Query(None),
    send_email: bool = Query(False),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Gera e baixa (ou envia por e-mail) o relatório de auditoria de NF-e."""
    q = db.query(Invoice)
    cnpjs = get_accessible_cnpjs(current_user)
    if cnpjs is not None:
        q = q.filter(Invoice.destinatario_cnpj.in_(cnpjs))
    if cnpj:
        q = q.filter(Invoice.destinatario_cnpj == cnpj)
    if status:
        q = q.filter(Invoice.status == status)
    if colecao:
        q = q.filter(Invoice.colecao == colecao)

    invoices = q.order_by(Invoice.destinatario_cnpj, Invoice.data_emissao).all()
    if not invoices:
        raise HTTPException(status_code=404, detail="Nenhuma nota encontrada com os filtros informados")

    pdf_bytes = generate_audit_report(invoices)
    divergence_count = sum(1 for inv in invoices if inv.tem_divergencia_preco or inv.tem_divergencia_prazo)

    if send_email:
        if current_user.role != UserRole.ADMIN:
            raise HTTPException(status_code=403, detail="Apenas administradores podem enviar relatórios por e-mail")
        ok = send_audit_report(pdf_bytes, len(invoices), divergence_count)
        if not ok:
            raise HTTPException(status_code=500, detail="Falha ao enviar e-mail")
        return {"message": "Relatório enviado por e-mail", "invoices": len(invoices), "divergencias": divergence_count}

    return StreamingResponse(
        io.BytesIO(pdf_bytes),
        media_type="application/pdf",
        headers={"Content-Disposition": "attachment; filename=conferencia_nf.pdf"},
    )


@router.get("/store-arrival-pdf/{store_id}")
def download_store_arrival_report(
    store_id: int,
    colecao: Optional[str] = Query(None),
    send_email: bool = Query(False),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Gera relatório de chegada de produtos para a loja."""
    store = db.query(Store).filter(Store.id == store_id, Store.is_active == True).first()
    if not store:
        raise HTTPException(status_code=404, detail="Loja não encontrada")

    # Verificar acesso
    cnpjs = get_accessible_cnpjs(current_user)
    if cnpjs is not None and store.cnpj not in cnpjs:
        raise HTTPException(status_code=403, detail="Acesso negado a esta loja")

    q = db.query(Invoice).filter(Invoice.destinatario_cnpj == store.cnpj)
    if colecao:
        q = q.filter(Invoice.colecao == colecao)

    invoices = q.order_by(Invoice.data_emissao.desc()).all()
    if not invoices:
        raise HTTPException(status_code=404, detail="Nenhuma nota encontrada para esta loja")

    pdf_bytes = generate_store_arrival_report(invoices, store.name, store.cnpj)

    if send_email and store.manager_emails:
        send_store_arrival_report(pdf_bytes, store.name, store.manager_emails, len(invoices))
        return {"message": f"Relatório enviado para {store.manager_emails}"}

    return StreamingResponse(
        io.BytesIO(pdf_bytes),
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename=chegada_{store.cnpj}.pdf"},
    )


@router.post("/send-all-store-reports", dependencies=[Depends(require_admin)])
def send_all_store_reports(
    colecao: Optional[str] = Query(None),
    db: Session = Depends(get_db),
):
    """Envia relatório de chegada para TODAS as lojas ativas com e-mails cadastrados."""
    stores = db.query(Store).filter(Store.is_active == True).all()
    results = []

    for store in stores:
        if not store.manager_emails:
            results.append({"loja": store.name, "status": "sem e-mails cadastrados"})
            continue

        q = db.query(Invoice).filter(Invoice.destinatario_cnpj == store.cnpj)
        if colecao:
            q = q.filter(Invoice.colecao == colecao)
        invoices = q.all()

        if not invoices:
            results.append({"loja": store.name, "status": "sem notas"})
            continue

        pdf_bytes = generate_store_arrival_report(invoices, store.name, store.cnpj)
        ok = send_store_arrival_report(pdf_bytes, store.name, store.manager_emails, len(invoices))
        results.append({
            "loja": store.name,
            "status": "enviado" if ok else "erro no envio",
            "emails": store.manager_emails,
        })

    return results


@router.post("/parse-catalog")
async def parse_catalog(
    file: UploadFile = File(...),
    _: User = Depends(require_admin),
):
    """Faz o parse do catálogo PDF da Hering e retorna os produtos encontrados."""
    pdf_bytes = await file.read()
    products = parse_catalog_pdf(pdf_bytes)
    return {
        "total": len(products),
        "products": [
            {
                "reference": p.reference,
                "description": p.description,
                "color": p.color,
                "sizes": p.sizes,
                "page": p.page,
            }
            for p in products
        ],
    }
