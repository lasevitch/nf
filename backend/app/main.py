from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import logging
import os

from app.database import create_tables
from app.routers import auth, stores, price_tables, invoices, reports
from app.core.security import get_password_hash

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Sistema de Conferência NF-e — Hering Franquias",
    description="Conferência automática de notas fiscais eletrônicas para rede de franquias Hering",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Em produção: listar domínios específicos
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(stores.router)
app.include_router(price_tables.router)
app.include_router(invoices.router)
app.include_router(reports.router)


@app.on_event("startup")
def startup():
    create_tables()
    _seed_initial_data()
    logger.info("Sistema iniciado com sucesso")


def _seed_initial_data():
    """Cria dados iniciais se o banco estiver vazio."""
    from app.database import SessionLocal
    from app.models.user import User, UserRole
    from app.models.discount_config import DiscountConfig

    db = SessionLocal()
    try:
        # Admin padrão
        if not db.query(User).filter(User.email == "admin@heringpoa.com.br").first():
            db.add(User(
                name="Administrador",
                email="admin@heringpoa.com.br",
                hashed_password=get_password_hash("hering@2024"),
                role=UserRole.ADMIN,
            ))
            logger.info("Usuário admin criado: admin@heringpoa.com.br / hering@2024")

        # Configuração de desconto padrão
        if not db.query(DiscountConfig).filter(DiscountConfig.group_name == "default").first():
            db.add(DiscountConfig(
                name="Grupo Principal",
                group_name="default",
                desconto_pex=4.0,
                desconto_sell_in=6.0,
                desconto_lucro_real=10.0,
                prazo_base_dias=56,
                prazo_bonus_sell_in_dias=28,
                indexador_financeiro=3.77,
                tolerancia_preco=0.02,
            ))
            logger.info("Configuração de desconto padrão criada")

        db.commit()
    finally:
        db.close()


@app.get("/api/health")
def health():
    return {"status": "ok", "service": "NF-e Hering Franquias"}
