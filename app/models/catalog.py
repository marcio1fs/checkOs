"""Catálogo padronizado de serviços, mecânicos/técnicos e boxes/elevadores."""
from datetime import datetime

from sqlalchemy import JSON, Boolean, Float, ForeignKey, Integer, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base

MONEY = Numeric(14, 2)


class ServiceItem(Base):
    """Item do catálogo padronizado de serviços (mão de obra)."""

    __tablename__ = "service_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    company_id: Mapped[int] = mapped_column(ForeignKey("companies.id"), nullable=False)
    code: Mapped[str | None] = mapped_column(String(40))
    description: Mapped[str] = mapped_column(String(200), nullable=False)
    estimated_minutes: Mapped[float | None] = mapped_column(Float)  # tempo padrão (min)
    labor_price: Mapped[float] = mapped_column(MONEY, default=0)  # valor da mão de obra
    category: Mapped[str | None] = mapped_column(String(80))  # motor, freio, suspensão...
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    notes: Mapped[str | None] = mapped_column(Text)


class Mechanic(Base):
    """Mecânico/técnico com especialidades e regras de comissão."""

    __tablename__ = "mechanics"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    company_id: Mapped[int] = mapped_column(ForeignKey("companies.id"), nullable=False)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"))  # usuário vinculado (opcional)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    phone: Mapped[str | None] = mapped_column(String(30))
    specialties: Mapped[list | None] = mapped_column(JSON, default=list)
    commission_mode: Mapped[str] = mapped_column(String(20), default="percent_labor")
    # percent_labor | percent_parts | fixed | none
    commission_percent: Mapped[float] = mapped_column(Float, default=0)
    commission_fixed: Mapped[float] = mapped_column(MONEY, default=0)
    hourly_rate: Mapped[float | None] = mapped_column(MONEY)  # valor/hora da mão de obra
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    notes: Mapped[str | None] = mapped_column(Text)


class Box(Base):
    """Box / elevador — capacidade física da oficina."""

    __tablename__ = "boxes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    company_id: Mapped[int] = mapped_column(ForeignKey("companies.id"), nullable=False)
    name: Mapped[str] = mapped_column(String(40), nullable=False)
    kind: Mapped[str] = mapped_column(String(20), default="box")  # box / elevador
    capacity: Mapped[int] = mapped_column(Integer, default=1)  # veículos simultâneos
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
