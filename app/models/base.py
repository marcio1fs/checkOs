"""Entidades base compartilhadas: empresa (multi-empresa), log de auditoria, anexos, notificações."""
import enum
from datetime import date, datetime

from sqlalchemy import (
    JSON,
    Boolean,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class EnumMixin:
    """Classes base para enums armazenados como string no Postgres."""


class MoneyMixin:
    """Colunas de valor monetário. No Postgres usamos NUMERIC(14,2)."""


class Company(Base):
    """Empresa/unidade (multi-empresa / multi-filial)."""

    __tablename__ = "companies"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    cnpj: Mapped[str | None] = mapped_column(String(20))
    email: Mapped[str | None] = mapped_column(String(200))
    phone: Mapped[str | None] = mapped_column(String(30))
    address: Mapped[str | None] = mapped_column(String(300))
    city: Mapped[str | None] = mapped_column(String(100))
    state: Mapped[str | None] = mapped_column(String(2))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    users: Mapped[list["CompanyMembership"]] = relationship(back_populates="company")


class CompanyMembership(Base):
    """Vínculo de usuário a uma empresa (um usuário pode ter múltiplas empresas)."""

    __tablename__ = "company_memberships"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    company_id: Mapped[int] = mapped_column(ForeignKey("companies.id"), nullable=False)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    is_default: Mapped[bool] = mapped_column(Boolean, default=False)

    company: Mapped[Company] = relationship(back_populates="users")


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    company_id: Mapped[int | None] = mapped_column(ForeignKey("companies.id"))
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    entity: Mapped[str] = mapped_column(String(60), nullable=False)
    entity_id: Mapped[int | None] = mapped_column(Integer)
    action: Mapped[str] = mapped_column(String(30), nullable=False)
    detail: Mapped[dict | None] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Attachment(Base):
    """Anexo (foto, laudo, documento) vinculado a qualquer entidade."""

    __tablename__ = "attachments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    company_id: Mapped[int | None] = mapped_column(ForeignKey("companies.id"))
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    path: Mapped[str] = mapped_column(String(500), nullable=False)
    content_type: Mapped[str | None] = mapped_column(String(100))
    entity: Mapped[str] = mapped_column(String(60), nullable=False)
    entity_id: Mapped[int | None] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Notification(Base):
    """Notificações automáticas (WhatsApp/e-mail/in-app)."""

    class Channel(str, enum.Enum):
        whatsapp = "whatsapp"
        email = "email"
        system = "system"

    __tablename__ = "notifications"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    company_id: Mapped[int | None] = mapped_column(ForeignKey("companies.id"))
    channel: Mapped[str] = mapped_column(String(20), default="system")
    target: Mapped[str | None] = mapped_column(String(200))  # phone/email/user id
    subject: Mapped[str | None] = mapped_column(String(200))
    body: Mapped[str] = mapped_column(Text, nullable=False)
    entity: Mapped[str | None] = mapped_column(String(60))
    entity_id: Mapped[int | None] = mapped_column(Integer)
    is_sent: Mapped[bool] = mapped_column(Boolean, default=False)
    sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


# Tipos de status reutilizáveis
class QuoteStatus(str, enum.Enum):
    draft = "rascunho"
    sent = "enviado"
    approved = "aprovado"
    refused = "recusado"
    expired = "expirado"


class AppointmentStatus(str, enum.Enum):
    pending = "agendado"
    confirmed = "confirmado"
    in_progress = "em_andamento"
    done = "concluído"
    cancelled = "cancelado"


class PaymentStatus(str, enum.Enum):
    pending = "aberto"
    paid = "pago"
    partially = "parcial"
    overdue = "atrasado"


class PaymentMethod(str, enum.Enum):
    cash = "dinheiro"
    bank_transfer = "pix"
    card = "cartão"
    boleto = "boleto"
    credit = "crediário"


class ReceivableStatus(str, enum.Enum):
    open = "aberto"
    paid = "pago"
    overdue = "atrasado"


class PayableStatus(str, enum.Enum):
    open = "aberto"
    paid = "pago"
    overdue = "atrasado"


class MoveType(str, enum.Enum):
    purchase = "entrada_compra"
    service_out = "saída_os"
    adjustment = "ajuste"
    transfer = "transferência"
    loss = "perda"
    reservation_out = "reserva"
    reservation_return = "retorno_reserva"


class VehicleType(str, enum.Enum):
    car = "carro"
    motorcycle = "moto"
    truck = "caminhão"
    other = "outro"


class ClientClass(str, enum.Enum):
    private = "particular"
    fleet = "frota"
    convention = "convênio"
    corporate = "corporativo"
    walk_in = "público"
