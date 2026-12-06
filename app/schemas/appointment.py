"""Schemas de agendamento."""
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict


class AppointmentBase(BaseModel):
    client_id: int
    vehicle_id: Optional[int] = None
    service_desc: str
    mechanic_id: Optional[int] = None
    box_id: Optional[int] = None
    start_at: datetime
    end_at: Optional[datetime] = None
    estimated_value: Optional[float] = None
    status: Optional[str] = None
    notes: Optional[str] = None


class AppointmentCreate(AppointmentBase):
    company_id: int | None = None


class AppointmentUpdate(BaseModel):
    client_id: Optional[int] = None
    vehicle_id: Optional[int] = None
    service_desc: Optional[str] = None
    mechanic_id: Optional[int] = None
    box_id: Optional[int] = None
    start_at: Optional[datetime] = None
    end_at: Optional[datetime] = None
    estimated_value: Optional[float] = None
    status: Optional[str] = None
    notes: Optional[str] = None


class AppointmentOut(AppointmentBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
    company_id: int | None = None
    confirmed_at: Optional[datetime] = None
    work_order_id: Optional[int] = None
    created_at: datetime
