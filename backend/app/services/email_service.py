"""
Serviço de busca de e-mails via IMAP.
Busca XMLs de NF-e e DANFEs no e-mail de auditoria.
"""
import imaplib
import email
import email.header
from email.message import Message
import re
import logging
from datetime import datetime, timedelta
from typing import Optional
from dataclasses import dataclass

from app.config import settings

logger = logging.getLogger(__name__)


@dataclass
class EmailAttachment:
    filename: str
    content: bytes
    content_type: str
    email_uid: str
    email_subject: str
    email_date: Optional[datetime]
    email_from: str


def decode_header_value(value: str) -> str:
    parts = email.header.decode_header(value)
    decoded = []
    for part, charset in parts:
        if isinstance(part, bytes):
            decoded.append(part.decode(charset or "utf-8", errors="replace"))
        else:
            decoded.append(part)
    return "".join(decoded)


def parse_email_date(date_str: str) -> Optional[datetime]:
    try:
        from email.utils import parsedate_to_datetime
        return parsedate_to_datetime(date_str).replace(tzinfo=None)
    except Exception:
        return None


class IMAPEmailService:
    def __init__(
        self,
        host: str = None,
        port: int = None,
        email_addr: str = None,
        password: str = None,
    ):
        self.host = host or settings.IMAP_HOST
        self.port = port or settings.IMAP_PORT
        self.email_addr = email_addr or settings.IMAP_EMAIL
        self.password = password or settings.IMAP_PASSWORD
        self._conn: Optional[imaplib.IMAP4_SSL] = None

    def connect(self):
        self._conn = imaplib.IMAP4_SSL(self.host, self.port)
        self._conn.login(self.email_addr, self.password)
        logger.info(f"Conectado ao IMAP: {self.host}")

    def disconnect(self):
        if self._conn:
            try:
                self._conn.logout()
            except Exception:
                pass
            self._conn = None

    def __enter__(self):
        self.connect()
        return self

    def __exit__(self, *args):
        self.disconnect()

    def fetch_nfe_attachments(
        self,
        days_back: int = 30,
        folder: str = "INBOX",
    ) -> list[EmailAttachment]:
        """
        Busca todos os anexos XML e PDF de NF-e nos últimos `days_back` dias.
        """
        if not self._conn:
            raise RuntimeError("Não conectado ao IMAP. Use o context manager.")

        self._conn.select(folder)

        since_date = (datetime.now() - timedelta(days=days_back)).strftime("%d-%b-%Y")
        # Busca e-mails com XML ou com "NF" no assunto
        _, msg_nums_xml = self._conn.search(None, f'(SINCE "{since_date}")')
        uid_list = msg_nums_xml[0].split()

        logger.info(f"Encontrados {len(uid_list)} e-mails nos últimos {days_back} dias")

        attachments: list[EmailAttachment] = []

        for uid in uid_list:
            try:
                _, msg_data = self._conn.fetch(uid, "(RFC822)")
                raw = msg_data[0][1]
                msg: Message = email.message_from_bytes(raw)

                subject = decode_header_value(msg.get("Subject", ""))
                from_addr = decode_header_value(msg.get("From", ""))
                date_str = msg.get("Date", "")
                email_date = parse_email_date(date_str)

                uid_str = uid.decode() if isinstance(uid, bytes) else str(uid)

                for part in msg.walk():
                    content_type = part.get_content_type()
                    filename = part.get_filename()
                    if filename:
                        filename = decode_header_value(filename)

                    # Capturar XMLs de NF-e
                    is_xml = (
                        content_type in ("text/xml", "application/xml", "application/octet-stream")
                        and filename
                        and filename.lower().endswith(".xml")
                    )
                    # Capturar DANFEs (PDF)
                    is_pdf = (
                        content_type == "application/pdf"
                        and filename
                        and filename.lower().endswith(".pdf")
                    )

                    if is_xml or is_pdf:
                        payload = part.get_payload(decode=True)
                        if payload:
                            attachments.append(EmailAttachment(
                                filename=filename,
                                content=payload,
                                content_type=content_type,
                                email_uid=uid_str,
                                email_subject=subject,
                                email_date=email_date,
                                email_from=from_addr,
                            ))

            except Exception as e:
                logger.warning(f"Erro ao processar e-mail {uid}: {e}")
                continue

        logger.info(f"Encontrados {len(attachments)} anexos de NF-e")
        return attachments

    def get_processed_uids(self, db_uids: set[str]) -> set[str]:
        """Retorna UIDs já processados (passados) para evitar reprocessamento."""
        return db_uids


def fetch_xml_attachments(days_back: int = 30) -> list[EmailAttachment]:
    """Convenience function para buscar XMLs."""
    with IMAPEmailService() as service:
        return service.fetch_nfe_attachments(days_back=days_back)
