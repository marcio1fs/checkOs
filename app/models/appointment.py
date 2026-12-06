"""Agendamentos (calendário, boxes e mecânicos)."""
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, Numeric, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.base import AppointmentStatus

MONEY = Numeric(14, 2)


class Appointment(Base):
    __tablename__ = "appointments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    company_id: Mapped[int] = mapped_column(ForeignKey("companies.id"), nullable=False)
    client_id: Mapped[int] = mapped_column(ForeignKey("clients.id"), nullable=False)
    vehicle_id: Mapped[int | None] = mapped_column(ForeignKey("vehicles.id"))
    service_desc: Mapped[str] = mapped_column(String(200), nullable=False)
    mechanic_id: Mapped[int | None] = mapped_column(ForeignKey("mechanics.id"))
    box_id: Mapped[int | None] = mapped_column(ForeignKey("boxes.id"))
    start_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    end_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    estimated_value: Mapped[float | None] = mapped_column(MONEY)
    status: Mapped[str] = mapped_column(String(20), default=AppointmentStatus.pending.value)
    notes: Mapped[str | None] = mapped_column(Text)
    confirmed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    work_order_id: Mapped[int | None] = mapped_column(
        ForeignKey("work_orders.id", use_alter=True, name="fk_appointments_work_order_id")
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
