"""Ordem de Serviço (OS): o coração operacional do sistema."""
import enum
from datetime import date, datetime

from sqlalchemy import (
    JSON,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.catalog import Mechanic

MONEY = Numeric(14, 2)


class WorkOrderType(str, enum.Enum):
    normal = "normal"
    warranty = "garantia"
    rework = "retrabalho"


class WorkOrderStatus(str, enum.Enum):
    open = "aberta"
    in_progress = "em_andamento"
    waiting_parts = "aguardando_peça"
    waiting_approval = "aguardando_aprovação"
    concluded = "concluída"
    delivered = "entregue"
    cancelled = "cancelada"


# Sequência de status válida para transições controladas
STATUS_FLOW = {
    WorkOrderStatus.open.value,
    WorkOrderStatus.in_progress.value,
    WorkOrderStatus.waiting_parts.value,
    WorkOrderStatus.waiting_approval.value,
    WorkOrderStatus.concluded.value,
    WorkOrderStatus.delivered.value,
    WorkOrderStatus.cancelled.value,
}


class WorkOrder(Base):
    __tablename__ = "work_orders"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    company_id: Mapped[int] = mapped_column(ForeignKey("companies.id"), nullable=False)
    number: Mapped[str] = mapped_column(String(40), nullable=False, index=True)
    type: Mapped[str] = mapped_column(String(20), default=WorkOrderType.normal.value)
    # --- Snapshot dos dados no momento da abertura ---
    client_id: Mapped[int] = mapped_column(ForeignKey("clients.id"), nullable=False)
    vehicle_id: Mapped[int | None] = mapped_column(ForeignKey("vehicles.id"))
    client_name: Mapped[str] = mapped_column(String(160))
    client_document: Mapped[str | None] = mapped_column(String(20))
    client_phone: Mapped[str | None] = mapped_column(String(30))
    vehicle_label: Mapped[str | None] = mapped_column(String(200))
    vehicle_plate: Mapped[str | None] = mapped_column(String(20))
    vehicle_odometer: Mapped[float | None] = mapped_column(Numeric(12, 1))
    # --- Controle de status ---
    status: Mapped[str] = mapped_column(String(30), default=WorkOrderStatus.open.value)
    # --- Checklist de entrada ---
    checklist_in: Mapped[dict | None] = mapped_column(JSON, default=dict)
    checklist_out: Mapped[dict | None] = mapped_column(JSON, default=dict)
    # --- Valores ---
    labor_total: Mapped[float] = mapped_column(MONEY, default=0)
    parts_total: Mapped[float] = mapped_column(MONEY, default=0)
    fees_total: Mapped[float] = mapped_column(MONEY, default=0)
    discount: Mapped[float] = mapped_column(MONEY, default=0)
    total: Mapped[float] = mapped_column(MONEY, default=0)
    paid_amount: Mapped[float] = mapped_column(MONEY, default=0)
    # --- Datas ---
    opened_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    scheduled_for: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    delivered_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    estimated_delivery: Mapped[date | None] = mapped_column(Date)
    # --- Garantia / retrabalho ---
    warranty_until: Mapped[date | None] = mapped_column(Date)  # garantia do serviço
    # --- Assinaturas ---
    signature_in_path: Mapped[str | None] = mapped_column(String(500))
    signature_out_path: Mapped[str | None] = mapped_column(String(500))
    # --- Observações ---
    observations: Mapped[str | None] = mapped_column(Text)  # visível ao cliente
    notes_internal: Mapped[str | None] = mapped_column(Text)  # interna
    # --- Vinculação ---
    quote_id: Mapped[int | None] = mapped_column(
        ForeignKey("quotes.id", use_alter=True, name="fk_work_orders_quote_id")
    )
    appointment_id: Mapped[int | None] = mapped_column(
        ForeignKey("appointments.id", use_alter=True, name="fk_work_orders_appointment_id")
    )
    parent_os_id: Mapped[int | None] = mapped_column(ForeignKey("work_orders.id"))  # OS de garantia/retrabalho
    created_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), onupdate=func.now())

    items: Mapped[list["WorkOrderItem"]] = relationship(
        back_populates="work_order", cascade="all, delete-orphan"
    )
    labor_entries: Mapped[list["LaborEntry"]] = relationship(
        back_populates="work_order", cascade="all, delete-orphan"
    )


class WorkOrderItem(Base):
    __tablename__ = "work_order_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    work_order_id: Mapped[int] = mapped_column(ForeignKey("work_orders.id"), nullable=False)
    kind: Mapped[str] = mapped_column(String(20), default="service")  # service | part | fee
    description: Mapped[str] = mapped_column(String(200), nullable=False)
    service_item_id: Mapped[int | None] = mapped_column(ForeignKey("service_items.id"))
    product_id: Mapped[int | None] = mapped_column(ForeignKey("products.id"))
    quantity: Mapped[float] = mapped_column(default=1)
    unit_price: Mapped[float] = mapped_column(MONEY, default=0)
    total: Mapped[float] = mapped_column(MONEY, default=0)
    notes: Mapped[str | None] = mapped_column(Text)

    work_order: Mapped[WorkOrder] = relationship(back_populates="items")


class LaborEntry(Base):
    """Registro de tempo trabalhado por mecânico em uma OS."""

    __tablename__ = "labor_entries"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    work_order_id: Mapped[int] = mapped_column(ForeignKey("work_orders.id"), nullable=False)
    mechanic_id: Mapped[int] = mapped_column(ForeignKey("mechanics.id"), nullable=False)
    minutes: Mapped[float] = mapped_column(default=0)  # minutos trabalhados
    description: Mapped[str | None] = mapped_column(String(200))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    work_order: Mapped[WorkOrder] = relationship(back_populates="labor_entries")
    mechanic: Mapped[Mechanic] = relationship()
