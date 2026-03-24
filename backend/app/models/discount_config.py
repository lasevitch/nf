from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime
from datetime import datetime

from app.database import Base


class DiscountConfig(Base):
    """
    Configuração de descontos e prazos por grupo de lojas.
    Permite pequenas variações entre os grupos internos do franqueado.
    """
    __tablename__ = "discount_configs"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)                  # Ex: "Grupo Principal", "Grupo B"
    group_name = Column(String(50), unique=True, nullable=False) # chave para vincular às lojas

    # Descontos (%)
    desconto_pex = Column(Float, default=4.0)                   # Programa de Excelência
    desconto_sell_in = Column(Float, default=6.0)               # Atingimento meta sell-in
    desconto_lucro_real = Column(Float, default=10.0)           # Benefício tributário lucro real

    # Prazo de pagamento
    prazo_base_dias = Column(Integer, default=56)               # Base: 5x (último vencimento)
    prazo_bonus_sell_in_dias = Column(Integer, default=28)      # Bônus por atingir meta sell-in
    # prazo_total = prazo_base + prazo_bonus = 84 dias

    # Indexador financeiro sobre o bônus de prazo (%)
    indexador_financeiro = Column(Float, default=3.77)

    # Tolerância de divergência aceitável (R$) — evita alertar por arredondamentos
    tolerancia_preco = Column(Float, default=0.02)

    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
