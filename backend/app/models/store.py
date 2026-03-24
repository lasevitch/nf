from sqlalchemy import Column, Integer, String, Boolean, DateTime, JSON
from datetime import datetime

from app.database import Base


class Store(Base):
    """Representa uma das 17 lojas Hering do grupo."""
    __tablename__ = "stores"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(150), nullable=False)
    cnpj = Column(String(18), unique=True, index=True, nullable=False)  # formato: 00.000.000/0001-00
    # E-mails do gerente/responsável que recebem relatório desta loja (JSON list)
    manager_emails = Column(JSON, default=list)
    # Grupo interno (para pequenas variações de política comercial)
    group_name = Column(String(50), nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
