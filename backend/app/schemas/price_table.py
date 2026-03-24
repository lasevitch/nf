from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime


class PriceTableItemBase(BaseModel):
    sku: str
    description: Optional[str] = None
    ncm: Optional[str] = None
    collection: Optional[str] = None
    season: Optional[str] = None
    table_price: float


class PriceTableItemCreate(PriceTableItemBase):
    pass


class PriceTableItemOut(PriceTableItemBase):
    id: int
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True


class PriceTableImport(BaseModel):
    collection: str
    items: List[PriceTableItemCreate]


class DiscountConfigBase(BaseModel):
    name: str
    group_name: str
    desconto_pex: float = 4.0
    desconto_sell_in: float = 6.0
    desconto_lucro_real: float = 10.0
    prazo_base_dias: int = 56
    prazo_bonus_sell_in_dias: int = 28
    indexador_financeiro: float = 3.77
    tolerancia_preco: float = 0.02


class DiscountConfigCreate(DiscountConfigBase):
    pass


class DiscountConfigUpdate(BaseModel):
    name: Optional[str] = None
    desconto_pex: Optional[float] = None
    desconto_sell_in: Optional[float] = None
    desconto_lucro_real: Optional[float] = None
    prazo_base_dias: Optional[int] = None
    prazo_bonus_sell_in_dias: Optional[int] = None
    indexador_financeiro: Optional[float] = None
    tolerancia_preco: Optional[float] = None


class DiscountConfigOut(DiscountConfigBase):
    id: int
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True
