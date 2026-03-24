from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from datetime import datetime
from app.models.invoice import InvoiceStatus


class InvoiceItemOut(BaseModel):
    id: int
    numero_item: int
    sku: str
    descricao: Optional[str]
    quantidade: float
    unidade: Optional[str]
    preco_unitario_nf: float
    valor_total_item: float
    desconto_item: float
    preco_tabela: Optional[float]
    preco_esperado: Optional[float]
    divergencia_unitaria: Optional[float]
    divergencia_total: Optional[float]
    tem_divergencia: bool

    class Config:
        from_attributes = True


class InvoiceOut(BaseModel):
    id: int
    chave_acesso: str
    numero_nf: str
    serie: Optional[str]
    emitente_cnpj: str
    emitente_nome: Optional[str]
    destinatario_cnpj: str
    destinatario_nome: Optional[str]
    data_emissao: datetime
    valor_total_produtos: float
    valor_total_nf: float
    parcelas: List[Dict[str, Any]]
    data_ultimo_vencimento: Optional[datetime]
    prazo_dias_calculado: Optional[int]
    status: InvoiceStatus
    tem_divergencia_preco: bool
    tem_divergencia_prazo: bool
    prazo_esperado_dias: Optional[int]
    observacoes: Optional[str]
    colecao: Optional[str]
    created_at: datetime
    items: List[InvoiceItemOut] = []

    class Config:
        from_attributes = True


class InvoiceSummary(BaseModel):
    id: int
    numero_nf: str
    destinatario_cnpj: str
    destinatario_nome: Optional[str]
    data_emissao: datetime
    valor_total_nf: float
    data_ultimo_vencimento: Optional[datetime]
    status: InvoiceStatus
    tem_divergencia_preco: bool
    tem_divergencia_prazo: bool

    class Config:
        from_attributes = True


class EmailFetchRequest(BaseModel):
    days_back: int = 30         # quantos dias atrás buscar
    colecao: Optional[str] = None  # vincular à coleção para cruzar preços


class ValidationRequest(BaseModel):
    invoice_id: int
    colecao: str
    group_name: str = "default"
