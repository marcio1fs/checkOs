"""Schemas do catálogo (serviços, mecânicos, boxes)."""
from typing import Optional

from pydantic import BaseModel, ConfigDict


class ServiceItemBase(BaseModel):
    code: Optional[str] = None
    description: str
    estimated_minutes: Optional[float] = None
    labor_price: float = 0
    category: Optional[str] = None
    is_active: bool = True
    notes: Optional[str] = None


class ServiceItemCreate(ServiceItemBase):
    company_id: int | None = None


class ServiceItemOut(ServiceItemBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
    company_id: int | None = None


class MechanicBase(BaseModel):
    user_id: Optional[int] = None
    name: str
    phone: Optional[str] = None
    specialties: Optional[list] = None
    commission_mode: str = "percent_labor"
    commission_percent: float = 0
    commission_fixed: float = 0
    hourly_rate: Optional[float] = None
    is_active: bool = True
    notes: Optional[str] = None


class MechanicCreate(MechanicBase):
    company_id: int | None = None


class MechanicOut(MechanicBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
    company_id: int | None = None


class BoxBase(BaseModel):
    name: str
    kind: str = "box"
    capacity: int = 1
    is_active: bool = True


class BoxCreate(BoxBase):
    company_id: int | None = None


class BoxOut(BoxBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
    company_id: int | None = None
