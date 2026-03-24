from sqlalchemy import Column, Integer, String, Float, DateTime, Boolean, Text, Enum, ForeignKey, JSON
from sqlalchemy.orm import relationship
from datetime import datetime
import enum

from app.database import Base


class InvoiceStatus(str, enum.Enum):
    PENDING = "pending"           # Aguardando validação
    OK = "ok"                     # Tudo conforme
    DIVERGENCE = "divergence"     # Divergência encontrada
    IGNORED = "ignored"           # Descartada manualmente


class Invoice(Base):
    """Nota Fiscal Eletrônica importada via XML."""
    __tablename__ = "invoices"

    id = Column(Integer, primary_key=True, index=True)

    # Dados da NF-e
    chave_acesso = Column(String(44), unique=True, index=True, nullable=False)
    numero_nf = Column(String(20), nullable=False)
    serie = Column(String(5), nullable=True)

    # Emitente (Hering)
    emitente_cnpj = Column(String(18), nullable=False)
    emitente_nome = Column(String(200), nullable=True)

    # Destinatário (nossa loja)
    destinatario_cnpj = Column(String(18), index=True, nullable=False)
    destinatario_nome = Column(String(200), nullable=True)

    # Datas
    data_emissao = Column(DateTime, nullable=False)
    data_saida = Column(DateTime, nullable=True)

    # Valores totais
    valor_total_produtos = Column(Float, nullable=False)
    valor_total_desconto = Column(Float, default=0.0)
    valor_total_nf = Column(Float, nullable=False)

    # Parcelas de pagamento (JSON: [{numero, vencimento, valor}])
    parcelas = Column(JSON, default=list)

    # Prazo máximo de pagamento (último vencimento)
    data_ultimo_vencimento = Column(DateTime, nullable=True)
    prazo_dias_calculado = Column(Integer, nullable=True)   # dias entre emissão e último vencimento

    # Validação
    status = Column(Enum(InvoiceStatus), default=InvoiceStatus.PENDING)
    tem_divergencia_preco = Column(Boolean, default=False)
    tem_divergencia_prazo = Column(Boolean, default=False)
    prazo_esperado_dias = Column(Integer, nullable=True)
    observacoes = Column(Text, nullable=True)

    # Colecao usada para cruzar com tabela de preços
    colecao = Column(String(50), nullable=True)

    # XML original e e-mail de origem
    xml_content = Column(Text, nullable=True)
    email_uid = Column(String(100), nullable=True)  # UID do e-mail de origem
    email_received_at = Column(DateTime, nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    items = relationship("InvoiceItem", back_populates="invoice", cascade="all, delete-orphan")


class InvoiceItem(Base):
    """Item (produto) de uma NF-e."""
    __tablename__ = "invoice_items"

    id = Column(Integer, primary_key=True, index=True)
    invoice_id = Column(Integer, ForeignKey("invoices.id"), nullable=False)

    numero_item = Column(Integer, nullable=False)   # nItem na NF-e
    sku = Column(String(50), index=True, nullable=False)
    descricao = Column(String(255), nullable=True)
    ncm = Column(String(10), nullable=True)

    # Valores na NF
    quantidade = Column(Float, nullable=False)
    unidade = Column(String(10), nullable=True)
    preco_unitario_nf = Column(Float, nullable=False)   # vUnCom
    valor_total_item = Column(Float, nullable=False)    # vProd
    desconto_item = Column(Float, default=0.0)

    # Validação vs tabela
    preco_tabela = Column(Float, nullable=True)         # preço de tabela bruto
    preco_esperado = Column(Float, nullable=True)       # após aplicar descontos configurados
    divergencia_unitaria = Column(Float, nullable=True) # preco_unitario_nf - preco_esperado
    divergencia_total = Column(Float, nullable=True)    # divergencia_unitaria * quantidade
    tem_divergencia = Column(Boolean, default=False)

    invoice = relationship("Invoice", back_populates="items")
