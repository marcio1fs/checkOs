"""Schemas da Ordem de Serviço."""
from datetime import date, datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict


class WorkOrderItemIn(BaseModel):
    kind: str = "service"  # service | part | fee
    description: str
    service_item_id: Optional[int] = None
    product_id: Optional[int] = None
    quantity: float = 1
    unit_price: float = 0
    notes: Optional[str] = None


class LaborEntryIn(BaseModel):
    mechanic_id: int
    minutes: float
    description: Optional[str] = None


class WorkOrderBase(BaseModel):
    client_id: int
    vehicle_id: Optional[int] = None
    type: str = "normal"
    status: Optional[str] = None
    checklist_in: Optional[dict] = None
    checklist_out: Optional[dict] = None
    discount: float = 0
    fees_total: float = 0
    observations: Optional[str] = None
    notes_internal: Optional[str] = None
    scheduled_for: Optional[datetime] = None
    estimated_delivery: Optional[date] = None
    warranty_until: Optional[date] = None
    quote_id: Optional[int] = None
    appointment_id: Optional[int] = None
    parent_os_id: Optional[int] = None


class WorkOrderCreate(WorkOrderBase):
    company_id: int
    items: list[WorkOrderItemIn] = []
    labor_entries: list[LaborEntryIn] = []


class WorkOrderUpdate(BaseModel):
    client_id: Optional[int] = None
    vehicle_id: Optional[int] = None
    type: Optional[str] = None
    status: Optional[str] = None
    checklist_in: Optional[dict] = None
    checklist_out: Optional[dict] = None
    discount: Optional[float] = None
    fees_total: Optional[float] = None
    observations: Optional[str] = None
    notes_internal: Optional[str] = None
    scheduled_for: Optional[datetime] = None
    estimated_delivery: Optional[date] = None
    warranty_until: Optional[date] = None
    parent_os_id: Optional[int] = None
    signature_out_path: Optional[str] = None


class LaborEntryOut(LaborEntryIn):
    model_config = ConfigDict(from_attributes=True)
    id: int
    work_order_id: int
    created_at: datetime


class WorkOrderItemOut(WorkOrderItemIn):
    model_config = ConfigDict(from_attributes=True)
    id: int
    total: float


class WorkOrderOut(WorkOrderBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
    company_id: int
    number: str
    client_name: str
    client_document: Optional[str] = None
    client_phone: Optional[str] = None
    vehicle_label: Optional[str] = None
    vehicle_plate: Optional[str] = None
    vehicle_odometer: Optional[float] = None
    labor_total: float
    parts_total: float
    total: float
    paid_amount: float
    opened_at: datetime
    closed_at: Optional[datetime] = None
    delivered_at: Optional[datetime] = None
    created_at: datetime
    items: list[WorkOrderItemOut] = []
    labor_entries: list[LaborEntryOut] = []
