"""
Parser de catálogo PDF da Hering.
Extrai informações de produtos (referência, descrição, grade de tamanhos)
para gerar o relatório de chegada de produtos para as lojas.

NOTA: Catálogos PDF da Hering têm estrutura variável por coleção.
      Este módulo tenta extrair texto e dados tabulares de forma genérica.
      O usuário pode fazer ajustes finos após verificar os resultados.
"""
import pdfplumber
import re
import io
import logging
from dataclasses import dataclass, field
from typing import Optional

logger = logging.getLogger(__name__)


@dataclass
class CatalogProduct:
    reference: str           # Referência / SKU
    description: str
    color: Optional[str] = None
    sizes: list[str] = field(default_factory=list)   # Grade de tamanhos
    page: int = 0
    raw_text: str = ""


def parse_catalog_pdf(pdf_bytes: bytes) -> list[CatalogProduct]:
    """
    Extrai produtos do catálogo PDF da Hering.
    Retorna lista de CatalogProduct com referência, descrição e grade.
    """
    products: list[CatalogProduct] = []

    try:
        with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
            for page_num, page in enumerate(pdf.pages, start=1):
                text = page.extract_text() or ""
                page_products = _extract_products_from_text(text, page_num)
                products.extend(page_products)

                # Também tenta extrair tabelas
                for table in page.extract_tables():
                    table_products = _extract_products_from_table(table, page_num)
                    products.extend(table_products)

    except Exception as e:
        logger.error(f"Erro ao parsear catálogo PDF: {e}")

    # Deduplica por referência
    seen = set()
    unique = []
    for p in products:
        if p.reference and p.reference not in seen:
            seen.add(p.reference)
            unique.append(p)

    logger.info(f"Catálogo: {len(unique)} produtos extraídos")
    return unique


# Padrões típicos de referências Hering (ex: 4E12, 4E12NG, 5H23)
REF_PATTERN = re.compile(r"\b([0-9][A-Z][0-9]{2}[A-Z0-9]{0,3})\b")
SIZE_PATTERN = re.compile(r"\b(PP|P|M|G|GG|GGG|XS|S|M|L|XL|XXL|[0-9]{1,2})\b")
COLOR_PATTERN = re.compile(r"\b(BRANCO|PRETO|AZUL|CINZA|MARROM|BEGE|VERDE|VERMELHO|ROSA|AMARELO|LARANJA)\b", re.IGNORECASE)


def _extract_products_from_text(text: str, page_num: int) -> list[CatalogProduct]:
    products = []
    lines = text.split("\n")

    for i, line in enumerate(lines):
        refs = REF_PATTERN.findall(line)
        for ref in refs:
            # Tenta pegar descrição nas linhas ao redor
            context_lines = lines[max(0, i-1):i+3]
            context = " ".join(context_lines)

            sizes = SIZE_PATTERN.findall(context)
            color_match = COLOR_PATTERN.search(context)
            color = color_match.group(0).title() if color_match else None

            # Descrição: tudo na linha exceto a referência
            desc = line.replace(ref, "").strip()
            desc = re.sub(r"\s+", " ", desc).strip()

            products.append(CatalogProduct(
                reference=ref,
                description=desc or f"Produto {ref}",
                color=color,
                sizes=list(dict.fromkeys(sizes)),  # preserva ordem, remove duplicatas
                page=page_num,
                raw_text=context[:200],
            ))

    return products


def _extract_products_from_table(table: list, page_num: int) -> list[CatalogProduct]:
    """Tenta extrair produtos de tabelas PDF."""
    products = []
    if not table or len(table) < 2:
        return products

    for row in table[1:]:  # pula header
        if not row:
            continue
        row_text = " ".join(str(cell or "") for cell in row)
        refs = REF_PATTERN.findall(row_text)
        for ref in refs:
            sizes = SIZE_PATTERN.findall(row_text)
            products.append(CatalogProduct(
                reference=ref,
                description=row_text[:100],
                sizes=list(dict.fromkeys(sizes)),
                page=page_num,
                raw_text=row_text[:200],
            ))

    return products
