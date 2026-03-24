from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.store import Store
from app.schemas.store import StoreCreate, StoreOut, StoreUpdate
from app.core.auth import require_admin, get_current_user
from app.models.user import User

router = APIRouter(prefix="/api/stores", tags=["stores"])


@router.get("/", response_model=list[StoreOut])
def list_stores(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    q = db.query(Store).filter(Store.is_active == True)
    # Acesso loja: ver apenas o próprio CNPJ
    if current_user.role != "admin" and current_user.cnpj:
        q = q.filter(Store.cnpj == current_user.cnpj)
    return q.all()


@router.post("/", response_model=StoreOut, dependencies=[Depends(require_admin)])
def create_store(payload: StoreCreate, db: Session = Depends(get_db)):
    existing = db.query(Store).filter(Store.cnpj == payload.cnpj).first()
    if existing:
        raise HTTPException(status_code=400, detail="CNPJ já cadastrado")
    store = Store(**payload.model_dump())
    db.add(store)
    db.commit()
    db.refresh(store)
    return store


@router.get("/{store_id}", response_model=StoreOut)
def get_store(store_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    store = db.query(Store).filter(Store.id == store_id).first()
    if not store:
        raise HTTPException(status_code=404, detail="Loja não encontrada")
    if current_user.role != "admin" and current_user.cnpj != store.cnpj:
        raise HTTPException(status_code=403, detail="Acesso negado")
    return store


@router.put("/{store_id}", response_model=StoreOut, dependencies=[Depends(require_admin)])
def update_store(store_id: int, payload: StoreUpdate, db: Session = Depends(get_db)):
    store = db.query(Store).filter(Store.id == store_id).first()
    if not store:
        raise HTTPException(status_code=404, detail="Loja não encontrada")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(store, field, value)
    db.commit()
    db.refresh(store)
    return store


@router.delete("/{store_id}", dependencies=[Depends(require_admin)])
def delete_store(store_id: int, db: Session = Depends(get_db)):
    store = db.query(Store).filter(Store.id == store_id).first()
    if not store:
        raise HTTPException(status_code=404, detail="Loja não encontrada")
    store.is_active = False
    db.commit()
    return {"ok": True}
