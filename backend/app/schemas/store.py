from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime


class StoreBase(BaseModel):
    name: str
    cnpj: str
    manager_emails: List[str] = []
    group_name: Optional[str] = None


class StoreCreate(StoreBase):
    pass


class StoreUpdate(BaseModel):
    name: Optional[str] = None
    manager_emails: Optional[List[str]] = None
    group_name: Optional[str] = None
    is_active: Optional[bool] = None


class StoreOut(StoreBase):
    id: int
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True
