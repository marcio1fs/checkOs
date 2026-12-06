"""Schemas de orçamento."""
from datetime import date, datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict


class QuoteItemIn(BaseModel):
    kind: str = "service"  # service | part | fee
    description: str
    service_item_id: Optional[int] = None
    product_id: Optional[int] = None
    quantity: float = 1
    unit_price: float = 0
    notes: Optional[str] = None


class QuoteBase(BaseModel):
    client_id: int
    vehicle_id: Optional[int] = None
    valid_until: Optional[date] = None
    status: Optional[str] = None
    discount: float = 0
    fees_total: float = 0
    observations: Optional[str] = None
    notes_internal: Optional[str] = None


class QuoteCreate(QuoteBase):
    company_id: int | None = None
    items: list[QuoteItemIn] = []


class QuoteUpdate(BaseModel):
    valid_until: Optional[date] = None
    status: Optional[str] = None
    discount: Optional[float] = None
    fees_total: Optional[float] = None
    observations: Optional[str] = None
    notes_internal: Optional[str] = None


class QuoteItemOut(QuoteItemIn):
    model_config = ConfigDict(from_attributes=True)
    id: int
    total: float


class QuoteOut(QuoteBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
    company_id: int | None = None
    number: str
    client_name: str
    vehicle_label: Optional[str] = None
    labor_total: float
    parts_total: float
    total: float
    sent_at: Optional[datetime] = None
    work_order_id: Optional[int] = None
    created_at: datetime
    items: list[QuoteItemOut] = []
