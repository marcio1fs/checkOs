"""Application factory e bootstrap inicial do CheckOS."""
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.core.config import settings
from app.core.database import init_db, SessionLocal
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


def bootstrap() -> None:
    """Cria a empresa padrão e o usuário administrador inicial."""
    init_db()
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
            admin = User(
                company_id=company.id,
                name="Administrador",
                username=settings.bootstrap_admin_user,
                password_hash=hash_password(settings.bootstrap_admin_pass),
                role="administrador",
                is_active=True,
            )
            db.add(admin)
            db.commit()
    finally:
        db.close()


@asynccontextmanager
async def lifespan(app: FastAPI):
    bootstrap()
    yield


app = FastAPI(title=settings.app_name, version="1.0.0", lifespan=lifespan)

app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))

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
    return {"status": "ok", "app": settings.app_name}
