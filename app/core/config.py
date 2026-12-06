"""Configuração central do CheckOS."""
import os
from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=str(BASE_DIR / ".env"), env_prefix="CHECKOS_", extra="ignore")

    app_name: str = "CheckOS"
    secret_key: str = "change-me-in-production"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 720

    # PostgreSQL. Usar a URI do Postgres provisionado.
    database_url: str = os.environ.get(
        "CHECKOS_DATABASE_URL",
        "postgresql+psycopg2://postgres:@/postgres?host=/tmp/checkos-pg",
    )

    # Whatsapp/e-mail (placeholder para integração futura)
    whatsapp_enabled: bool = False
    whatsapp_token: str = ""
    whatsapp_phone_number_id: str = ""
    smtp_host: str = ""
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_from: str = ""

    upload_dir: str = str(BASE_DIR / "data" / "uploads")
    pdf_dir: str = str(BASE_DIR / "data" / "pdf")

    # Perfil padrão criado no bootstrap
    bootstrap_admin_user: str = "admin"
    bootstrap_admin_pass: str = "admin123"


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
Path(settings.upload_dir).mkdir(parents=True, exist_ok=True)
Path(settings.pdf_dir).mkdir(parents=True, exist_ok=True)
