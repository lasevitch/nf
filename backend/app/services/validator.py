"""
Motor de validação de NF-e.

Regras validadas:
1. Preço unitário de cada item vs preço esperado (tabela - descontos configurados)
2. Prazo do último vencimento vs prazo esperado (base + bônus sell-in)

Lógica de desconto (aplicação sequencial, padrão comercial brasileiro):
    preco_esperado = tabela × (1 - pex/100) × (1 - sell_in/100) × (1 - lucro_real/100)
"""
from datetime import datetime, timedelta
from typing import Optional
from sqlalchemy.orm import Session

from app.models.invoice import Invoice, InvoiceItem, InvoiceStatus
from app.models.price_table import PriceTable
from app.models.discount_config import DiscountConfig
from app.services.xml_parser import ParsedInvoice


def calcular_preco_esperado(
    preco_tabela: float,
    desconto_pex: float,
    desconto_sell_in: float,
    desconto_lucro_real: float,
) -> float:
    """Aplica descontos sequencialmente sobre o preço de tabela."""
    preco = preco_tabela
    preco *= (1 - desconto_pex / 100)
    preco *= (1 - desconto_sell_in / 100)
    preco *= (1 - desconto_lucro_real / 100)
    return round(preco, 4)


def calcular_prazo_esperado(prazo_base: int, prazo_bonus: int) -> int:
    return prazo_base + prazo_bonus


def validate_invoice(
    db: Session,
    invoice: Invoice,
    colecao: str,
    group_name: str = "default",
) -> Invoice:
    """
    Valida os itens e o prazo de uma NF-e já salva no banco.
    Atualiza os campos de divergência e retorna a invoice atualizada.
    """
    # Buscar configuração de desconto para o grupo
    config = (
        db.query(DiscountConfig)
        .filter(DiscountConfig.group_name == group_name, DiscountConfig.is_active == True)
        .first()
    )
    if not config:
        # Usar configuração padrão embutida se não houver nenhuma cadastrada
        class DefaultConfig:
            desconto_pex = 4.0
            desconto_sell_in = 6.0
            desconto_lucro_real = 10.0
            prazo_base_dias = 56
            prazo_bonus_sell_in_dias = 28
            tolerancia_preco = 0.02
        config = DefaultConfig()

    prazo_esperado = calcular_prazo_esperado(config.prazo_base_dias, config.prazo_bonus_sell_in_dias)
    invoice.prazo_esperado_dias = prazo_esperado
    invoice.colecao = colecao

    # --- Validação de PRAZO ---
    tem_divergencia_prazo = False
    if invoice.data_emissao and invoice.data_ultimo_vencimento:
        prazo_real = (invoice.data_ultimo_vencimento.date() - invoice.data_emissao.date()).days
        invoice.prazo_dias_calculado = prazo_real
        # Tolerância de ±1 dia para diferenças de feriados/finais de semana
        if abs(prazo_real - prazo_esperado) > 1:
            tem_divergencia_prazo = True

    invoice.tem_divergencia_prazo = tem_divergencia_prazo

    # --- Validação de PREÇO por item ---
    tem_divergencia_preco = False

    for item in invoice.items:
        # Buscar preço na tabela vigente para este SKU e coleção
        pt = (
            db.query(PriceTable)
            .filter(
                PriceTable.sku == item.sku,
                PriceTable.collection == colecao,
                PriceTable.is_active == True,
            )
            .first()
        )

        if not pt:
            # SKU não encontrado na tabela — não é possível validar
            item.preco_tabela = None
            item.preco_esperado = None
            item.divergencia_unitaria = None
            item.divergencia_total = None
            item.tem_divergencia = False
            continue

        preco_esperado_item = calcular_preco_esperado(
            pt.table_price,
            config.desconto_pex,
            config.desconto_sell_in,
            config.desconto_lucro_real,
        )

        divergencia = round(item.preco_unitario_nf - preco_esperado_item, 4)

        item.preco_tabela = pt.table_price
        item.preco_esperado = preco_esperado_item
        item.divergencia_unitaria = divergencia
        item.divergencia_total = round(divergencia * item.quantidade, 2)
        item.tem_divergencia = abs(divergencia) > config.tolerancia_preco

        if item.tem_divergencia:
            tem_divergencia_preco = True

    invoice.tem_divergencia_preco = tem_divergencia_preco

    if tem_divergencia_preco or tem_divergencia_prazo:
        invoice.status = InvoiceStatus.DIVERGENCE
    else:
        invoice.status = InvoiceStatus.OK

    db.commit()
    db.refresh(invoice)
    return invoice


def build_invoice_from_parsed(parsed: ParsedInvoice, email_uid: Optional[str] = None) -> dict:
    """
    Constrói o dicionário para criar um objeto Invoice a partir de um ParsedInvoice.
    """
    parcelas_json = [
        {
            "numero": p.numero,
            "vencimento": p.vencimento.isoformat(),
            "valor": p.valor,
        }
        for p in parsed.parcelas
    ]

    ultimo_vencimento = parsed.parcelas[-1].vencimento if parsed.parcelas else None

    return dict(
        chave_acesso=parsed.chave_acesso,
        numero_nf=parsed.numero_nf,
        serie=parsed.serie,
        emitente_cnpj=parsed.emitente_cnpj,
        emitente_nome=parsed.emitente_nome,
        destinatario_cnpj=parsed.destinatario_cnpj,
        destinatario_nome=parsed.destinatario_nome,
        data_emissao=parsed.data_emissao,
        data_saida=parsed.data_saida,
        valor_total_produtos=parsed.valor_total_produtos,
        valor_total_desconto=parsed.valor_total_desconto,
        valor_total_nf=parsed.valor_total_nf,
        parcelas=parcelas_json,
        data_ultimo_vencimento=ultimo_vencimento,
        email_uid=email_uid,
        status=InvoiceStatus.PENDING,
    )
