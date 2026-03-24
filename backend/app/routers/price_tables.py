from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.orm import Session
from typing import Optional
import csv
import io
import openpyxl

from app.database import get_db
from app.models.price_table import PriceTable
from app.models.discount_config import DiscountConfig
from app.schemas.price_table import (
    PriceTableItemCreate, PriceTableItemOut,
    PriceTableImport,
    DiscountConfigCreate, DiscountConfigOut, DiscountConfigUpdate,
)
from app.core.auth import require_admin, get_current_user
from app.models.user import User

router = APIRouter(prefix="/api/price-tables", tags=["price-tables"])


# ── Tabela de preços ──────────────────────────────────────────────────────────

@router.get("/", response_model=list[PriceTableItemOut])
def list_prices(
    collection: Optional[str] = None,
    sku: Optional[str] = None,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    q = db.query(PriceTable).filter(PriceTable.is_active == True)
    if collection:
        q = q.filter(PriceTable.collection == collection)
    if sku:
        q = q.filter(PriceTable.sku.ilike(f"%{sku}%"))
    return q.order_by(PriceTable.collection, PriceTable.sku).all()


@router.get("/collections")
def list_collections(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    rows = db.query(PriceTable.collection).distinct().filter(PriceTable.is_active == True).all()
    return [r[0] for r in rows if r[0]]


@router.post("/import-json", response_model=dict, dependencies=[Depends(require_admin)])
def import_prices_json(payload: PriceTableImport, db: Session = Depends(get_db)):
    """Importa tabela de preços via JSON."""
    created = 0
    updated = 0
    for item in payload.items:
        existing = (
            db.query(PriceTable)
            .filter(PriceTable.sku == item.sku, PriceTable.collection == payload.collection)
            .first()
        )
        if existing:
            existing.table_price = item.table_price
            existing.description = item.description or existing.description
            existing.ncm = item.ncm or existing.ncm
            existing.is_active = True
            updated += 1
        else:
            db.add(PriceTable(
                sku=item.sku,
                description=item.description,
                ncm=item.ncm,
                collection=payload.collection,
                season=item.season,
                table_price=item.table_price,
            ))
            created += 1
    db.commit()
    return {"created": created, "updated": updated, "collection": payload.collection}


@router.post("/import-csv", response_model=dict, dependencies=[Depends(require_admin)])
async def import_prices_csv(
    collection: str,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    """
    Importa tabela de preços via CSV.
    Colunas esperadas: sku, description, ncm, table_price, season (opcional)
    """
    content = await file.read()
    text = content.decode("utf-8-sig")  # lida com BOM do Excel
    reader = csv.DictReader(io.StringIO(text))

    created = 0
    updated = 0
    errors = []

    for i, row in enumerate(reader, start=2):
        try:
            sku = (row.get("sku") or row.get("SKU") or row.get("Referência") or "").strip()
            price_raw = (row.get("table_price") or row.get("Preço") or row.get("Valor") or "0").strip()
            price = float(price_raw.replace("R$", "").replace(".", "").replace(",", ".").strip())
            if not sku or price <= 0:
                continue

            existing = db.query(PriceTable).filter(
                PriceTable.sku == sku, PriceTable.collection == collection
            ).first()

            data = dict(
                sku=sku,
                description=(row.get("description") or row.get("Descrição") or "").strip(),
                ncm=(row.get("ncm") or row.get("NCM") or "").strip(),
                collection=collection,
                season=(row.get("season") or row.get("Estação") or "").strip(),
                table_price=price,
            )

            if existing:
                for k, v in data.items():
                    setattr(existing, k, v)
                existing.is_active = True
                updated += 1
            else:
                db.add(PriceTable(**data))
                created += 1

        except Exception as e:
            errors.append(f"Linha {i}: {e}")

    db.commit()
    return {"created": created, "updated": updated, "errors": errors, "collection": collection}


@router.post("/import-xlsx", response_model=dict, dependencies=[Depends(require_admin)])
async def import_prices_xlsx(
    collection: str,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    """Importa tabela de preços via Excel (.xlsx)."""
    content = await file.read()
    wb = openpyxl.load_workbook(io.BytesIO(content), data_only=True)
    ws = wb.active

    headers = [str(cell.value or "").strip().lower() for cell in ws[1]]

    def col(row, name_variants: list[str]):
        for v in name_variants:
            if v in headers:
                return row[headers.index(v)]
        return None

    created = 0
    updated = 0
    errors = []

    for i, row in enumerate(ws.iter_rows(min_row=2, values_only=True), start=2):
        try:
            sku = str(col(row, ["sku", "referência", "ref", "código"]) or "").strip()
            price_raw = col(row, ["table_price", "preço", "valor", "price"])
            if not sku or price_raw is None:
                continue
            price = float(str(price_raw).replace("R$", "").replace(".", "").replace(",", ".").strip())
            if price <= 0:
                continue

            description = str(col(row, ["description", "descrição", "produto"]) or "").strip()
            ncm = str(col(row, ["ncm"]) or "").strip()
            season = str(col(row, ["season", "estação", "coleção"]) or "").strip()

            existing = db.query(PriceTable).filter(
                PriceTable.sku == sku, PriceTable.collection == collection
            ).first()

            data = dict(sku=sku, description=description, ncm=ncm,
                        collection=collection, season=season, table_price=price)

            if existing:
                for k, v in data.items():
                    setattr(existing, k, v)
                existing.is_active = True
                updated += 1
            else:
                db.add(PriceTable(**data))
                created += 1

        except Exception as e:
            errors.append(f"Linha {i}: {e}")

    db.commit()
    return {"created": created, "updated": updated, "errors": errors, "collection": collection}


@router.delete("/collection/{collection}", dependencies=[Depends(require_admin)])
def deactivate_collection(collection: str, db: Session = Depends(get_db)):
    db.query(PriceTable).filter(PriceTable.collection == collection).update({"is_active": False})
    db.commit()
    return {"ok": True}


# ── Configuração de descontos ─────────────────────────────────────────────────

@router.get("/discount-configs", response_model=list[DiscountConfigOut])
def list_discount_configs(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    return db.query(DiscountConfig).filter(DiscountConfig.is_active == True).all()


@router.post("/discount-configs", response_model=DiscountConfigOut, dependencies=[Depends(require_admin)])
def create_discount_config(payload: DiscountConfigCreate, db: Session = Depends(get_db)):
    existing = db.query(DiscountConfig).filter(DiscountConfig.group_name == payload.group_name).first()
    if existing:
        raise HTTPException(status_code=400, detail="Grupo já cadastrado")
    config = DiscountConfig(**payload.model_dump())
    db.add(config)
    db.commit()
    db.refresh(config)
    return config


@router.put("/discount-configs/{config_id}", response_model=DiscountConfigOut, dependencies=[Depends(require_admin)])
def update_discount_config(config_id: int, payload: DiscountConfigUpdate, db: Session = Depends(get_db)):
    config = db.query(DiscountConfig).filter(DiscountConfig.id == config_id).first()
    if not config:
        raise HTTPException(status_code=404, detail="Configuração não encontrada")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(config, field, value)
    db.commit()
    db.refresh(config)
    return config
