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


class ServiceItemUpdate(BaseModel):
    code: Optional[str] = None
    description: Optional[str] = None
    estimated_minutes: Optional[float] = None
    labor_price: Optional[float] = None
    category: Optional[str] = None
    is_active: Optional[bool] = None
    notes: Optional[str] = None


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


class MechanicUpdate(BaseModel):
    user_id: Optional[int] = None
    name: Optional[str] = None
    phone: Optional[str] = None
    specialties: Optional[list] = None
    commission_mode: Optional[str] = None
    commission_percent: Optional[float] = None
    commission_fixed: Optional[float] = None
    hourly_rate: Optional[float] = None
    is_active: Optional[bool] = None
    notes: Optional[str] = None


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


class BoxUpdate(BaseModel):
    name: Optional[str] = None
    kind: Optional[str] = None
    capacity: Optional[int] = None
    is_active: Optional[bool] = None


class BoxOut(BoxBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
    company_id: int | None = None
