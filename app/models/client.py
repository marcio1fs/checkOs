"""Clientes (PF/PJ) e veículos."""
from datetime import date, datetime

from sqlalchemy import JSON, Date, DateTime, Float, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import ClientClass, VehicleType


class Client(Base):
    __tablename__ = "clients"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    company_id: Mapped[int] = mapped_column(ForeignKey("companies.id"), nullable=False)
    kind: Mapped[str] = mapped_column(String(2), default="PF")  # PF / PJ
    name: Mapped[str] = mapped_column(String(160), nullable=False)  # nome ou razão social
    document: Mapped[str | None] = mapped_column(String(20))  # CPF ou CNPJ
    email: Mapped[str | None] = mapped_column(String(200))
    phone: Mapped[str | None] = mapped_column(String(30))
    whatsapp: Mapped[str | None] = mapped_column(String(30))
    address: Mapped[str | None] = mapped_column(String(300))
    city: Mapped[str | None] = mapped_column(String(100))
    state: Mapped[str | None] = mapped_column(String(2))
    classification: Mapped[str] = mapped_column(String(30), default=ClientClass.private.value)
    notes: Mapped[str | None] = mapped_column(Text)
    # Dados complementares PJ (inscrição estadual, etc.)
    extra: Mapped[dict | None] = mapped_column(JSON)
    is_active: Mapped[bool] = mapped_column(default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    vehicles: Mapped[list["Vehicle"]] = relationship(
        back_populates="client", cascade="all, delete-orphan"
    )


class Vehicle(Base):
    __tablename__ = "vehicles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    company_id: Mapped[int] = mapped_column(ForeignKey("companies.id"), nullable=False)
    client_id: Mapped[int] = mapped_column(ForeignKey("clients.id"), nullable=False)
    plate: Mapped[str | None] = mapped_column(String(20), index=True)
    brand: Mapped[str | None] = mapped_column(String(80))
    model: Mapped[str | None] = mapped_column(String(120))
    year_model: Mapped[str | None] = mapped_column(String(10))
    chassi: Mapped[str | None] = mapped_column(String(60))
    renavam: Mapped[str | None] = mapped_column(String(20))
    cor: Mapped[str | None] = mapped_column(String(80))
    fuel: Mapped[str | None] = mapped_column(String(30))
    vehicle_type: Mapped[str] = mapped_column(String(30), default=VehicleType.car.value)
    odometer: Mapped[float | None] = mapped_column(Float)  # km atual
    warranty_until: Mapped[date | None] = mapped_column(Date)  # garantia da montadora
    last_service_date: Mapped[date | None] = mapped_column(Date)
    next_revision_date: Mapped[date | None] = mapped_column(Date)  # revisão programada
    notes: Mapped[str | None] = mapped_column(Text)
    is_active: Mapped[bool] = mapped_column(default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    client: Mapped[Client] = relationship(back_populates="vehicles")
    photos: Mapped[list["VehiclePhoto"]] = relationship(
        back_populates="vehicle", cascade="all, delete-orphan"
    )


class VehiclePhoto(Base):
    __tablename__ = "vehicle_photos"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    vehicle_id: Mapped[int] = mapped_column(ForeignKey("vehicles.id"), nullable=False)
    kind: Mapped[str] = mapped_column(String(20), default="entrada")  # entrada / saída
    filename: Mapped[str] = mapped_column(String(255))
    path: Mapped[str] = mapped_column(String(500))
    note: Mapped[str | None] = mapped_column(String(300))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    vehicle: Mapped[Vehicle] = relationship(back_populates="photos")
