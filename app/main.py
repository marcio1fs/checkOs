"""Application factory e bootstrap inicial do CheckOS."""
from contextlib import asynccontextmanager
import logging
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi import HTTPException
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.core.config import settings
from app.core.database import check_db_schema, SessionLocal
from app.api.routes import (
    appointments,
    auth,
    catalog,
    clients,
    finance,
    inventory,
    quotes,
    reports,
    workorders,
)

BASE_DIR = Path(__file__).resolve().parent
logger = logging.getLogger(__name__)


def bootstrap() -> None:
    """Cria a empresa padrão e o usuário administrador inicial."""
    import secrets as py_secrets

    check_db_schema()
    from sqlalchemy import select
    from app.models.base import Company
    from app.models.user import User
    from app.core.security import hash_password

    db = SessionLocal()
    try:
        company = db.execute(select(Company).limit(1)).scalars().first()
        if company is None:
            company = Company(name="Oficina Padrão", is_active=True)
            db.add(company)
            db.commit()
            db.refresh(company)
        admin = db.execute(
            select(User).where(User.username == settings.bootstrap_admin_user)
        ).scalars().first()
        if admin is None:
            if settings.environment == "production" and not settings.bootstrap_admin_pass:
                raise RuntimeError(
                    "Defina CHECKOS_BOOTSTRAP_ADMIN_PASS para criar o administrador inicial em produção"
                )
            admin_pass = settings.bootstrap_admin_pass or py_secrets.token_urlsafe(12)
            admin = User(
                company_id=company.id,
                name="Administrador",
                username=settings.bootstrap_admin_user,
                password_hash=hash_password(admin_pass),
                role="administrador",
                is_active=True,
            )
            db.add(admin)
            db.commit()
            if not settings.bootstrap_admin_pass:
                print(
                    f"Administrador inicial criado: {settings.bootstrap_admin_user} / {admin_pass}. "
                    "Guarde esta senha e configure CHECKOS_BOOTSTRAP_ADMIN_PASS antes do próximo deploy."
                )
    finally:
        db.close()


@asynccontextmanager
async def lifespan(app: FastAPI):
    bootstrap()
    yield


app = FastAPI(
    title=settings.app_name,
    version="1.0.0",
    lifespan=lifespan,
    docs_url=None if settings.environment == "production" else "/docs",
    redoc_url=None if settings.environment == "production" else "/redoc",
)

app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))


@app.middleware("http")
async def limit_multipart_request_size(request: Request, call_next):
    if request.headers.get("content-type", "").startswith("multipart/form-data"):
        content_length = request.headers.get("content-length")
        if content_length is not None:
            try:
                body_size = int(content_length)
            except ValueError:
                return JSONResponse(status_code=400, content={"detail": "Content-Length inválido"})
            if body_size < 0:
                return JSONResponse(status_code=400, content={"detail": "Content-Length inválido"})
            if body_size > 11 * 1024 * 1024:
                return JSONResponse(status_code=413, content={"detail": "Requisição excede o limite de upload"})
    return await call_next(request)


# Rotas da API
app.include_router(auth.router)
app.include_router(auth.users_router)
app.include_router(clients.router)
app.include_router(catalog.router)
app.include_router(quotes.router)
app.include_router(appointments.router)
app.include_router(workorders.router)
app.include_router(inventory.router)
app.include_router(finance.router)
app.include_router(reports.router)


@app.get("/")
def index(request: Request):
    return templates.TemplateResponse(request, "index.html")


@app.get("/health")
def health():
    from sqlalchemy import text
    from sqlalchemy.exc import SQLAlchemyError

    from app.core.database import engine

    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
    except SQLAlchemyError as exc:
        logger.exception("Banco indisponível durante health check")
        raise HTTPException(status_code=503, detail="Banco de dados indisponível") from exc
    return {"status": "ok", "app": settings.app_name}
