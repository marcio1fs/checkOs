"""Configuração central do CheckOS.

Segredos (chave JWT, senha inicial do admin) NÃO são armazenados em código.
Em produção são obrigatórios no ambiente; em desenvolvimento, a chave JWT e a
senha inicial do admin podem ser geradas localmente.
"""
import os
import secrets
from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent.parent
DATA_DIR = BASE_DIR / "data"


def _load_or_create_secret(filename: str) -> str:
    """Gera um segredo aleatório e o persiste em arquivo gitignored,
    ou retorna o valor já armazenado. Nunca hardcoded no repositório.
    """
    DATA_DIR.mkdir(parents=True, exist_ok=True, mode=0o700)
    path = DATA_DIR / filename
    if path.exists():
        return path.read_text(encoding="utf-8").strip()
    token = secrets.token_urlsafe(48)
    try:
        descriptor = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    except FileExistsError:
        return path.read_text(encoding="utf-8").strip()
    with os.fdopen(descriptor, "w", encoding="utf-8") as secret_file:
        secret_file.write(token)
    return token


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=str(BASE_DIR / ".env"), env_prefix="CHECKOS_", extra="ignore")

    app_name: str = "CheckOS"
    environment: Literal["development", "production"] = "development"

    # Chave JWT: vem do ambiente; se não estiver definida, geramos uma
    # aleatória persistida em data/jwt_secret.key (fora do Git).
    secret_key: str = ""

    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 720

    # PostgreSQL. Usar a URI do Postgres provisionado.
    database_url: str = ""

    # Whatsapp/e-mail (placeholder para integração futura)
    whatsapp_enabled: bool = False
    whatsapp_token: str = ""
    whatsapp_phone_number_id: str = ""
    smtp_host: str = ""
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_from: str = ""

    upload_dir: str = str(DATA_DIR / "uploads")
    pdf_dir: str = str(DATA_DIR / "pdf")

    # Perfil padrão criado no bootstrap. A senha vem do ambiente; se
    # ausente, é gerada aleatoriamente e exibida no console na 1ª inicialização.
    bootstrap_admin_user: str = "admin"
    bootstrap_admin_pass: str = ""

    @model_validator(mode="after")
    def validate_production_settings(self):
        if not self.database_url:
            raise ValueError("CHECKOS_DATABASE_URL é obrigatório")
        if self.environment == "production":
            if not self.secret_key:
                raise ValueError("CHECKOS_SECRET_KEY é obrigatório em produção")
            if len(self.secret_key) < 32:
                raise ValueError("CHECKOS_SECRET_KEY deve ter pelo menos 32 caracteres em produção")
            if self.database_url.startswith("postgresql+psycopg2://postgres:@/"):
                raise ValueError("CHECKOS_DATABASE_URL deve apontar para um PostgreSQL de produção")
        return self


@lru_cache
def get_settings() -> Settings:
    s = Settings()
    if not s.secret_key:
        if s.environment == "production":
            raise ValueError("CHECKOS_SECRET_KEY é obrigatório em produção")
        s.secret_key = _load_or_create_secret("jwt_secret.key")
    return s


settings = get_settings()
Path(settings.upload_dir).mkdir(parents=True, exist_ok=True)
Path(settings.pdf_dir).mkdir(parents=True, exist_ok=True)
