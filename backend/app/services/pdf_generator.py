"""
Gerador de relatórios PDF para divergências de NF-e.

Gera dois tipos de relatório:
1. Relatório de Conferência de NF (auditoria/financeiro)
   - Divergências em vermelho e destaque
   - Resumo de prazos e valores corretos

2. Relatório de Chegada de Produtos (para as lojas)
   - Lista do que vai chegar com grade de tamanhos
   - Itens com custo acima do esperado destacados
"""
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm, cm
from reportlab.platypus import (
    SimpleDocTemplate, Table, TableStyle, Paragraph,
    Spacer, HRFlowable, KeepTogether
)
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from datetime import datetime
from typing import Optional
import io

from app.models.invoice import Invoice, InvoiceStatus


# Paleta de cores
HERING_RED = colors.HexColor("#C8102E")
HERING_DARK = colors.HexColor("#1A1A1A")
DIVERGENCE_BG = colors.HexColor("#FFF0F0")
DIVERGENCE_TEXT = colors.HexColor("#C8102E")
OK_BG = colors.HexColor("#F0FFF4")
OK_TEXT = colors.HexColor("#276749")
HEADER_BG = colors.HexColor("#1A1A1A")
LIGHT_GRAY = colors.HexColor("#F5F5F5")
MID_GRAY = colors.HexColor("#CCCCCC")


def _make_styles():
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(
        "Title1",
        parent=styles["Heading1"],
        fontSize=16,
        textColor=HERING_DARK,
        spaceAfter=4,
    ))
    styles.add(ParagraphStyle(
        "SubTitle",
        parent=styles["Normal"],
        fontSize=10,
        textColor=colors.grey,
        spaceAfter=10,
    ))
    styles.add(ParagraphStyle(
        "SectionHeader",
        parent=styles["Heading2"],
        fontSize=11,
        textColor=colors.white,
        backColor=HEADER_BG,
        leftIndent=5,
        rightIndent=5,
        spaceAfter=4,
        spaceBefore=12,
    ))
    styles.add(ParagraphStyle(
        "DivergenceLabel",
        parent=styles["Normal"],
        fontSize=9,
        textColor=DIVERGENCE_TEXT,
        fontName="Helvetica-Bold",
    ))
    styles.add(ParagraphStyle(
        "OkLabel",
        parent=styles["Normal"],
        fontSize=9,
        textColor=OK_TEXT,
    ))
    styles.add(ParagraphStyle(
        "CellNormal",
        parent=styles["Normal"],
        fontSize=8,
        leading=10,
    ))
    styles.add(ParagraphStyle(
        "CellBold",
        parent=styles["Normal"],
        fontSize=8,
        leading=10,
        fontName="Helvetica-Bold",
    ))
    styles.add(ParagraphStyle(
        "CellRed",
        parent=styles["Normal"],
        fontSize=8,
        leading=10,
        fontName="Helvetica-Bold",
        textColor=DIVERGENCE_TEXT,
    ))
    return styles


def _fmt_money(value: Optional[float]) -> str:
    if value is None:
        return "-"
    return f"R$ {value:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def _fmt_date(dt: Optional[datetime]) -> str:
    if dt is None:
        return "-"
    return dt.strftime("%d/%m/%Y")


def generate_audit_report(invoices: list[Invoice], generated_at: Optional[datetime] = None) -> bytes:
    """
    Gera o relatório de auditoria de NF-e agrupado por CNPJ.
    Divergências ficam em destaque vermelho.
    """
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=15 * mm,
        rightMargin=15 * mm,
        topMargin=20 * mm,
        bottomMargin=15 * mm,
    )
    styles = _make_styles()
    story = []
    generated_at = generated_at or datetime.now()

    # Cabeçalho
    story.append(Paragraph("CONFERÊNCIA DE NOTAS FISCAIS — HERING FRANQUIAS", styles["Title1"]))
    story.append(Paragraph(
        f"Gerado em {generated_at.strftime('%d/%m/%Y às %H:%M')} | "
        f"{len(invoices)} nota(s) analisada(s)",
        styles["SubTitle"],
    ))
    story.append(HRFlowable(width="100%", thickness=2, color=HERING_RED, spaceAfter=10))

    # Agrupar por CNPJ destinatário
    by_cnpj: dict[str, list[Invoice]] = {}
    for inv in invoices:
        by_cnpj.setdefault(inv.destinatario_cnpj, []).append(inv)

    for cnpj, cnpj_invoices in sorted(by_cnpj.items()):
        loja_nome = cnpj_invoices[0].destinatario_nome or cnpj
        total_divergencia = sum(
            sum((it.divergencia_total or 0) for it in inv.items if it.tem_divergencia)
            for inv in cnpj_invoices
        )

        # Seção por CNPJ
        header_text = f"LOJA: {loja_nome} | CNPJ: {cnpj}"
        story.append(Paragraph(header_text, styles["SectionHeader"]))

        if total_divergencia != 0:
            sign = "a mais" if total_divergencia > 0 else "a menos"
            story.append(Paragraph(
                f"⚠ DIVERGÊNCIA TOTAL: {_fmt_money(abs(total_divergencia))} cobrado {sign} do esperado",
                styles["DivergenceLabel"],
            ))
            story.append(Spacer(1, 4))

        for inv in cnpj_invoices:
            _add_invoice_block(story, styles, inv)

        story.append(Spacer(1, 8))

    doc.build(story)
    return buffer.getvalue()


def _add_invoice_block(story, styles, inv: Invoice):
    """Adiciona bloco de uma NF dentro do relatório."""
    has_div = inv.tem_divergencia_preco or inv.tem_divergencia_prazo

    # Mini cabeçalho da NF
    status_label = "⚠ DIVERGÊNCIA" if has_div else "✓ CONFORME"
    status_color = DIVERGENCE_TEXT if has_div else OK_TEXT
    status_style = ParagraphStyle(
        f"status_{inv.id}",
        parent=styles["CellBold"],
        textColor=status_color,
        fontSize=9,
    )

    nf_info = (
        f"NF {inv.numero_nf} | Emissão: {_fmt_date(inv.data_emissao)} | "
        f"Último venc.: {_fmt_date(inv.data_ultimo_vencimento)} | "
        f"Total: {_fmt_money(inv.valor_total_nf)}"
    )
    story.append(Paragraph(nf_info, styles["CellNormal"]))
    story.append(Paragraph(status_label, status_style))

    # Divergência de prazo
    if inv.tem_divergencia_prazo:
        msg = (
            f"⚠ PRAZO INCORRETO: NF com {inv.prazo_dias_calculado} dias | "
            f"Esperado: {inv.prazo_esperado_dias} dias da emissão"
        )
        story.append(Paragraph(msg, styles["CellRed"]))

    # Tabela de itens
    col_widths = [30 * mm, 65 * mm, 20 * mm, 25 * mm, 25 * mm, 25 * mm]
    headers = ["SKU", "Descrição", "Qtd", "Preço NF", "Esperado", "Diferença"]

    rows = [headers]
    row_styles: list[tuple] = []
    row_idx = 1  # linha 0 é o header

    for item in inv.items:
        if item.tem_divergencia:
            preco_nf_str = _fmt_money(item.preco_unitario_nf)
            esperado_str = _fmt_money(item.preco_esperado)
            diff_str = _fmt_money(item.divergencia_total)
            rows.append([
                item.sku,
                (item.descricao or "")[:45],
                f"{item.quantidade:.0f}",
                preco_nf_str,
                esperado_str,
                diff_str,
            ])
            row_styles.append(("BACKGROUND", (0, row_idx), (-1, row_idx), DIVERGENCE_BG))
            row_styles.append(("TEXTCOLOR", (0, row_idx), (-1, row_idx), DIVERGENCE_TEXT))
            row_styles.append(("FONTNAME", (0, row_idx), (-1, row_idx), "Helvetica-Bold"))
        else:
            rows.append([
                item.sku,
                (item.descricao or "")[:45],
                f"{item.quantidade:.0f}",
                _fmt_money(item.preco_unitario_nf),
                _fmt_money(item.preco_esperado),
                "OK",
            ])
        row_idx += 1

    table = Table(rows, colWidths=col_widths, repeatRows=1)
    base_style = [
        ("BACKGROUND", (0, 0), (-1, 0), HEADER_BG),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 7),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, LIGHT_GRAY]),
        ("GRID", (0, 0), (-1, -1), 0.3, MID_GRAY),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("ALIGN", (2, 0), (-1, -1), "RIGHT"),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ] + row_styles

    table.setStyle(TableStyle(base_style))
    story.append(KeepTogether([table]))
    story.append(Spacer(1, 6))


def generate_store_arrival_report(
    invoices: list[Invoice],
    store_name: str,
    store_cnpj: str,
) -> bytes:
    """
    Relatório para a loja com o que vai chegar:
    - Lista de produtos por NF
    - Itens com custo divergente em destaque
    """
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=15 * mm,
        rightMargin=15 * mm,
        topMargin=20 * mm,
        bottomMargin=15 * mm,
    )
    styles = _make_styles()
    story = []

    story.append(Paragraph(f"PRODUTOS A RECEBER — {store_name}", styles["Title1"]))
    story.append(Paragraph(
        f"CNPJ: {store_cnpj} | Gerado em {datetime.now().strftime('%d/%m/%Y às %H:%M')}",
        styles["SubTitle"],
    ))
    story.append(HRFlowable(width="100%", thickness=2, color=HERING_RED, spaceAfter=10))

    for inv in invoices:
        story.append(Paragraph(
            f"NF {inv.numero_nf} — Emissão: {_fmt_date(inv.data_emissao)} — "
            f"Vencimento: {_fmt_date(inv.data_ultimo_vencimento)} — Total: {_fmt_money(inv.valor_total_nf)}",
            styles["CellBold"],
        ))

        col_widths = [35 * mm, 70 * mm, 20 * mm, 10 * mm, 27 * mm, 25 * mm]
        headers = ["Ref./SKU", "Descrição", "Qtd", "Un", "Custo Unit.", "Status"]
        rows = [headers]
        row_styles = []
        row_idx = 1

        for item in inv.items:
            status = "⚠ DIVERGENTE" if item.tem_divergencia else "Conforme"
            rows.append([
                item.sku,
                (item.descricao or "")[:50],
                f"{item.quantidade:.0f}",
                item.unidade or "UN",
                _fmt_money(item.preco_unitario_nf),
                status,
            ])
            if item.tem_divergencia:
                row_styles.append(("BACKGROUND", (0, row_idx), (-1, row_idx), DIVERGENCE_BG))
                row_styles.append(("TEXTCOLOR", (4, row_idx), (-1, row_idx), DIVERGENCE_TEXT))
                row_styles.append(("FONTNAME", (4, row_idx), (-1, row_idx), "Helvetica-Bold"))
            row_idx += 1

        table = Table(rows, colWidths=col_widths, repeatRows=1)
        base_style = [
            ("BACKGROUND", (0, 0), (-1, 0), HEADER_BG),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 7),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, LIGHT_GRAY]),
            ("GRID", (0, 0), (-1, -1), 0.3, MID_GRAY),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("TOPPADDING", (0, 0), (-1, -1), 3),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ] + row_styles

        table.setStyle(TableStyle(base_style))
        story.append(KeepTogether([table]))
        story.append(Spacer(1, 8))

    doc.build(story)
    return buffer.getvalue()
