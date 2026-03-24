"""
Parser de NF-e (Nota Fiscal Eletrônica) no padrão SEFAZ.
Suporta os layouts 3.10 e 4.00 da NF-e.
"""
from lxml import etree
from datetime import datetime
from typing import Optional
from dataclasses import dataclass, field
import re

# Namespace padrão NF-e
NFE_NS = "http://www.portalfiscal.inf.br/nfe"
NS = {"nfe": NFE_NS}


@dataclass
class ParsedItem:
    numero_item: int
    sku: str
    descricao: str
    ncm: str
    quantidade: float
    unidade: str
    preco_unitario: float
    valor_total: float
    desconto: float = 0.0


@dataclass
class ParsedParcela:
    numero: str
    vencimento: datetime
    valor: float


@dataclass
class ParsedInvoice:
    chave_acesso: str
    numero_nf: str
    serie: str
    emitente_cnpj: str
    emitente_nome: str
    destinatario_cnpj: str
    destinatario_nome: str
    data_emissao: datetime
    data_saida: Optional[datetime]
    valor_total_produtos: float
    valor_total_desconto: float
    valor_total_nf: float
    parcelas: list[ParsedParcela] = field(default_factory=list)
    items: list[ParsedItem] = field(default_factory=list)


def _clean_cnpj(value: str) -> str:
    """Normaliza CNPJ para formato com máscara: 00.000.000/0001-00"""
    digits = re.sub(r"\D", "", value or "")
    if len(digits) == 14:
        return f"{digits[:2]}.{digits[2:5]}.{digits[5:8]}/{digits[8:12]}-{digits[12:]}"
    return value


def _get_text(element, xpath: str, ns: dict = NS) -> str:
    nodes = element.xpath(xpath, namespaces=ns)
    if nodes:
        return (nodes[0].text or "").strip()
    return ""


def _get_float(element, xpath: str, ns: dict = NS) -> float:
    text = _get_text(element, xpath, ns)
    try:
        return float(text)
    except (ValueError, TypeError):
        return 0.0


def _parse_datetime(value: str) -> Optional[datetime]:
    """Parse datas no formato NF-e: YYYY-MM-DDTHH:MM:SS-03:00 ou YYYY-MM-DD"""
    if not value:
        return None
    try:
        # Remove timezone offset
        clean = re.sub(r"[+-]\d{2}:\d{2}$", "", value).strip()
        if "T" in clean:
            return datetime.strptime(clean, "%Y-%m-%dT%H:%M:%S")
        return datetime.strptime(clean, "%Y-%m-%d")
    except ValueError:
        return None


def parse_nfe_xml(xml_content: str | bytes) -> ParsedInvoice:
    """
    Faz o parse completo de um XML de NF-e.
    Retorna um ParsedInvoice com todos os dados necessários para validação.
    """
    if isinstance(xml_content, str):
        xml_content = xml_content.encode("utf-8")

    try:
        root = etree.fromstring(xml_content)
    except etree.XMLSyntaxError as e:
        raise ValueError(f"XML inválido: {e}")

    # Suporte a nfeProc (com protocolo) ou NFe (sem protocolo)
    inf_nfe = (
        root.find(".//nfe:infNFe", NS)
        or root.find(".//{%s}infNFe" % NFE_NS)
    )
    if inf_nfe is None:
        raise ValueError("Estrutura de NF-e não encontrada no XML")

    # Chave de acesso (atributo Id sem o prefixo "NFe")
    chave_raw = inf_nfe.get("Id", "")
    chave_acesso = chave_raw.replace("NFe", "").strip()

    # Identificação
    ide = inf_nfe.find("nfe:ide", NS)
    numero_nf = _get_text(ide, "nfe:nNF")
    serie = _get_text(ide, "nfe:serie")
    data_emissao = _parse_datetime(_get_text(ide, "nfe:dEmi") or _get_text(ide, "nfe:dhEmi"))
    data_saida = _parse_datetime(_get_text(ide, "nfe:dSaiEnt") or _get_text(ide, "nfe:dhSaiEnt"))

    # Emitente
    emit = inf_nfe.find("nfe:emit", NS)
    emitente_cnpj = _clean_cnpj(_get_text(emit, "nfe:CNPJ"))
    emitente_nome = _get_text(emit, "nfe:xNome") or _get_text(emit, "nfe:xFant")

    # Destinatário
    dest = inf_nfe.find("nfe:dest", NS)
    destinatario_cnpj = _clean_cnpj(_get_text(dest, "nfe:CNPJ") or _get_text(dest, "nfe:CPF"))
    destinatario_nome = _get_text(dest, "nfe:xNome")

    # Totais
    total = inf_nfe.find(".//nfe:ICMSTot", NS)
    valor_total_produtos = _get_float(total, "nfe:vProd")
    valor_total_desconto = _get_float(total, "nfe:vDesc")
    valor_total_nf = _get_float(total, "nfe:vNF")

    # Itens
    items: list[ParsedItem] = []
    for det in inf_nfe.findall("nfe:det", NS):
        n_item = int(det.get("nItem", "0"))
        prod = det.find("nfe:prod", NS)
        if prod is None:
            continue
        item = ParsedItem(
            numero_item=n_item,
            sku=_get_text(prod, "nfe:cProd"),
            descricao=_get_text(prod, "nfe:xProd"),
            ncm=_get_text(prod, "nfe:NCM"),
            quantidade=_get_float(prod, "nfe:qCom"),
            unidade=_get_text(prod, "nfe:uCom"),
            preco_unitario=_get_float(prod, "nfe:vUnCom"),
            valor_total=_get_float(prod, "nfe:vProd"),
            desconto=_get_float(prod, "nfe:vDesc"),
        )
        items.append(item)

    # Parcelas (cobr/dup)
    parcelas: list[ParsedParcela] = []
    cobr = inf_nfe.find("nfe:cobr", NS)
    if cobr is not None:
        for dup in cobr.findall("nfe:dup", NS):
            venc_str = _get_text(dup, "nfe:dVenc")
            venc = _parse_datetime(venc_str)
            if venc:
                parcelas.append(ParsedParcela(
                    numero=_get_text(dup, "nfe:nDup"),
                    vencimento=venc,
                    valor=_get_float(dup, "nfe:vDup"),
                ))

    # Ordenar parcelas por vencimento
    parcelas.sort(key=lambda p: p.vencimento)

    return ParsedInvoice(
        chave_acesso=chave_acesso,
        numero_nf=numero_nf,
        serie=serie,
        emitente_cnpj=emitente_cnpj,
        emitente_nome=emitente_nome,
        destinatario_cnpj=destinatario_cnpj,
        destinatario_nome=destinatario_nome,
        data_emissao=data_emissao,
        data_saida=data_saida,
        valor_total_produtos=valor_total_produtos,
        valor_total_desconto=valor_total_desconto,
        valor_total_nf=valor_total_nf,
        parcelas=parcelas,
        items=items,
    )
