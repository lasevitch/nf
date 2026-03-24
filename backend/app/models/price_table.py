from sqlalchemy import Column, Integer, String, Float, DateTime, Boolean, UniqueConstraint
from datetime import datetime

from app.database import Base


class PriceTable(Base):
    """
    Tabela de preços vigente da Hering.
    O usuário importa via CSV/Excel com SKU + preço de tabela.
    O sistema aplica os descontos configurados para calcular o preço esperado na NF.
    """
    __tablename__ = "price_tables"

    id = Column(Integer, primary_key=True, index=True)
    sku = Column(String(50), index=True, nullable=False)        # cProd na NF-e
    description = Column(String(255), nullable=True)
    ncm = Column(String(10), nullable=True)
    collection = Column(String(50), nullable=True)              # Ex: "Verão 2026"
    season = Column(String(20), nullable=True)                  # Ex: "V26", "I26"
    table_price = Column(Float, nullable=False)                 # Preço de tabela (sem desconto)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    __table_args__ = (
        UniqueConstraint("sku", "collection", name="uq_sku_collection"),
    )
