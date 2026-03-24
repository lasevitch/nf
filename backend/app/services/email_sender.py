"""
Serviço de envio de e-mails com relatórios PDF em anexo.
"""
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from email import encoders
import logging
from datetime import datetime

from app.config import settings

logger = logging.getLogger(__name__)


def send_report_email(
    to_emails: list[str],
    subject: str,
    body_html: str,
    attachments: list[tuple[str, bytes]],  # [(filename, pdf_bytes), ...]
) -> bool:
    """
    Envia e-mail com relatório PDF em anexo.
    Retorna True em caso de sucesso.
    """
    if not to_emails:
        logger.warning("Nenhum destinatário para envio de e-mail")
        return False

    try:
        msg = MIMEMultipart("mixed")
        msg["Subject"] = subject
        msg["From"] = settings.SMTP_EMAIL
        msg["To"] = ", ".join(to_emails)

        msg.attach(MIMEText(body_html, "html"))

        for filename, pdf_bytes in attachments:
            part = MIMEBase("application", "pdf")
            part.set_payload(pdf_bytes)
            encoders.encode_base64(part)
            part.add_header("Content-Disposition", f'attachment; filename="{filename}"')
            msg.attach(part)

        with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT) as server:
            server.starttls()
            server.login(settings.SMTP_EMAIL, settings.SMTP_PASSWORD)
            server.sendmail(settings.SMTP_EMAIL, to_emails, msg.as_string())

        logger.info(f"E-mail enviado para {to_emails}: {subject}")
        return True

    except Exception as e:
        logger.error(f"Erro ao enviar e-mail: {e}")
        return False


def send_audit_report(pdf_bytes: bytes, invoice_count: int, divergence_count: int) -> bool:
    """Envia o relatório de auditoria para os e-mails configurados."""
    date_str = datetime.now().strftime("%d/%m/%Y")
    subject = f"Conferência NF-e Hering — {date_str} — {invoice_count} notas ({divergence_count} divergências)"

    body = f"""
    <html><body>
    <h2>Conferência de Notas Fiscais — Hering Franquias</h2>
    <p><strong>Data:</strong> {date_str}</p>
    <p><strong>Notas analisadas:</strong> {invoice_count}</p>
    <p><strong>Notas com divergência:</strong> <span style="color: {'red' if divergence_count else 'green'}">
        {divergence_count}</span></p>
    <p>Relatório detalhado em anexo.</p>
    <hr>
    <small>Sistema de Conferência NF-e — Hering Franquias</small>
    </body></html>
    """

    return send_report_email(
        to_emails=settings.report_emails_list,
        subject=subject,
        body_html=body,
        attachments=[(f"conferencia_nf_{datetime.now().strftime('%Y%m%d')}.pdf", pdf_bytes)],
    )


def send_store_arrival_report(
    pdf_bytes: bytes,
    store_name: str,
    to_emails: list[str],
    nf_count: int,
) -> bool:
    """Envia o relatório de chegada de produtos para a loja."""
    date_str = datetime.now().strftime("%d/%m/%Y")
    subject = f"Produtos a Receber — {store_name} — {date_str}"

    body = f"""
    <html><body>
    <h2>Produtos a Receber — {store_name}</h2>
    <p><strong>Data:</strong> {date_str}</p>
    <p><strong>Notas fiscais:</strong> {nf_count}</p>
    <p>Relatório detalhado de produtos em anexo.</p>
    <hr>
    <small>Sistema de Conferência NF-e — Hering Franquias</small>
    </body></html>
    """

    return send_report_email(
        to_emails=to_emails,
        subject=subject,
        body_html=body,
        attachments=[(f"chegada_produtos_{store_name.replace(' ', '_')}_{datetime.now().strftime('%Y%m%d')}.pdf", pdf_bytes)],
    )
