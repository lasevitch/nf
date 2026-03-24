from pydantic_settings import BaseSettings
from typing import Optional
import secrets


class Settings(BaseSettings):
    SECRET_KEY: str = secrets.token_urlsafe(32)
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 480
    DATABASE_URL: str = "sqlite:///./nf_hering.db"

    # IMAP
    IMAP_HOST: str = "mail.heringpoa.com.br"
    IMAP_PORT: int = 993
    IMAP_EMAIL: str = ""
    IMAP_PASSWORD: str = ""

    # SMTP
    SMTP_HOST: str = "mail.heringpoa.com.br"
    SMTP_PORT: int = 465
    SMTP_EMAIL: str = ""
    SMTP_PASSWORD: str = ""

    # Relatórios
    REPORT_EMAILS: str = ""

    # Descontos padrão
    DESCONTO_PEX: float = 4.0
    DESCONTO_SELL_IN: float = 6.0
    DESCONTO_LUCRO_REAL: float = 10.0

    # Prazos
    PRAZO_BASE_DIAS: int = 56
    PRAZO_BONUS_SELL_IN_DIAS: int = 28

    class Config:
        env_file = ".env"

    @property
    def report_emails_list(self) -> list[str]:
        if not self.REPORT_EMAILS:
            return []
        return [e.strip() for e in self.REPORT_EMAILS.split(",") if e.strip()]


settings = Settings()
