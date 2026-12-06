"""Schemas de clientes e veículos."""
from datetime import date, datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class ClientBase(BaseModel):
    kind: str = "PF"
    name: str
    document: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    whatsapp: Optional[str] = None
    address: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    classification: str = "particular"
    notes: Optional[str] = None
    is_active: bool = True


class ClientCreate(ClientBase):
    company_id: int | None = None


class ClientUpdate(BaseModel):
    kind: Optional[str] = None
    name: Optional[str] = None
    document: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    whatsapp: Optional[str] = None
    address: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    classification: Optional[str] = None
    notes: Optional[str] = None
    is_active: Optional[bool] = None


class ClientOut(ClientBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
    company_id: int | None = None
    created_at: datetime


class VehicleBase(BaseModel):
    client_id: int
    plate: Optional[str] = None
    brand: Optional[str] = None
    model: Optional[str] = None
    year_model: Optional[str] = None
    chassi: Optional[str] = None
    renavam: Optional[str] = None
    cor: Optional[str] = None
    fuel: Optional[str] = None
    vehicle_type: str = "carro"
    odometer: Optional[float] = None
    warranty_until: Optional[date] = None
    last_service_date: Optional[date] = None
    next_revision_date: Optional[date] = None
    notes: Optional[str] = None
    is_active: bool = True


class VehicleCreate(VehicleBase):
    company_id: int | None = None


class VehicleUpdate(BaseModel):
    client_id: Optional[int] = None
    plate: Optional[str] = None
    brand: Optional[str] = None
    model: Optional[str] = None
    year_model: Optional[str] = None
    chassi: Optional[str] = None
    renavam: Optional[str] = None
    cor: Optional[str] = None
    fuel: Optional[str] = None
    vehicle_type: Optional[str] = None
    odometer: Optional[float] = None
    warranty_until: Optional[date] = None
    last_service_date: Optional[date] = None
    next_revision_date: Optional[date] = None
    notes: Optional[str] = None
    is_active: Optional[bool] = None


class VehicleOut(VehicleBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
    company_id: int | None = None
    created_at: datetime
