"""Usuários, funções e permissões granulares."""
import enum

from sqlalchemy import JSON, Boolean, DateTime, ForeignKey, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import Company, CompanyMembership


class RoleEnum(str, enum.Enum):
    admin = "administrador"
    manager = "gerente"
    receptionist = "recepcionista"
    mechanic = "mecânico"
    finance = "financeiro"
    stock = "estoque"


# Mapeamento de função -> conjunto de permissões (código granular módulo.ação)
ROLE_PERMISSIONS: dict[str, set[str]] = {
    RoleEnum.admin.value: {"*"},
    RoleEnum.manager.value: {
        "clients.*", "vehicles.*", "quotes.*", "appointments.*", "workorders.*",
        "mechanics.*", "catalog.*", "inventory.*", "finance.view", "reports.*",
        "users.view", "boxes.*", "notifications.*",
    },
    RoleEnum.receptionist.value: {
        "clients.*", "vehicles.*", "quotes.*", "appointments.*", "workorders.create",
        "workorders.view", "workorders.update", "notifications.*", "dashboard.view",
    },
    RoleEnum.mechanic.value: {
        "workorders.view", "workorders.update_status", "workorders.add_labor",
        "workorders.add_attachment", "dashboard.view", "appointments.view",
    },
    RoleEnum.finance.value: {
        "finance.*", "quotes.view", "workorders.view", "reports.view", "dashboard.view",
        "clients.view", "vehicles.view",
    },
    RoleEnum.stock.value: {
        "inventory.*", "catalog.view", "workorders.view", "dashboard.view",
    },
}


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    company_id: Mapped[int] = mapped_column(ForeignKey("companies.id"), nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    username: Mapped[str] = mapped_column(String(60), unique=True, nullable=False)
    email: Mapped[str | None] = mapped_column(String(200), unique=True)
    phone: Mapped[str | None] = mapped_column(String(30))
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(30), default=RoleEnum.receptionist.value)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    # Overrides de permissões (adiciona/remove códigos granulares)
    extra_permissions: Mapped[list | None] = mapped_column(JSON, default=list)
    extra_denied: Mapped[list | None] = mapped_column(JSON, default=list)
    last_login: Mapped[object | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[object] = mapped_column(DateTime(timezone=True), server_default=func.now())

    company: Mapped[Company] = relationship()

    def permissions(self) -> set[str]:
        perms = set(ROLE_PERMISSIONS.get(self.role, set()))
        for p in (self.extra_permissions or []):
            perms.add(p)
        for p in (self.extra_denied or []):
            perms.discard(p)
        return perms

    def has(self, permission: str) -> bool:
        perms = self.permissions()
        return "*" in perms or permission in perms
