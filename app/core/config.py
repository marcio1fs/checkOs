"""Configuração central do CheckOS.

Segredos (chave JWT, senha inicial do admin) NÃO são armazenados em código.
São lidos do ambiente (variáveis CHECKOS_*). Quando ausentes, são gerados
automaticamente em tempo de execução e persistidos em arquivo local
(fora do Git), para que não haja segredos hardcoded no repositório.
"""
import os
import secrets
from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent.parent
DATA_DIR = BASE_DIR / "data"


def _load_or_create_secret(filename: str) -> str:
    """Gera um segredo aleatório e o persiste em arquivo gitignored,
    ou retorna o valor já armazenado. Nunca hardcoded no repositório.
    """
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    path = DATA_DIR / filename
    if path.exists():
        return path.read_text(encoding="utf-8").strip()
    token = secrets.token_urlsafe(48)
    path.write_text(token, encoding="utf-8")
    return token


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=str(BASE_DIR / ".env"), env_prefix="CHECKOS_", extra="ignore")

    app_name: str = "CheckOS"

    # Chave JWT: vem do ambiente; se não estiver definida, geramos uma
    # aleatória persistida em data/jwt_secret.key (fora do Git).
    secret_key: str = ""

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

    upload_dir: str = str(DATA_DIR / "uploads")
    pdf_dir: str = str(DATA_DIR / "pdf")

    # Perfil padrão criado no bootstrap. A senha vem do ambiente; se
    # ausente, é gerada aleatoriamente e exibida no console na 1ª inicialização.
    bootstrap_admin_user: str = "admin"
    bootstrap_admin_pass: str = ""


@lru_cache
def get_settings() -> Settings:
    s = Settings()
    # Garante que secret_key nunca fique vazia: gera/persiste se necessário.
    if not s.secret_key:
        s.secret_key = _load_or_create_secret("jwt_secret.key")
    return s


settings = get_settings()
Path(settings.upload_dir).mkdir(parents=True, exist_ok=True)
Path(settings.pdf_dir).mkdir(parents=True, exist_ok=True)
