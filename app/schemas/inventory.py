"""Schemas de estoque."""
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class ProductBase(BaseModel):
    code: str
    original_code: Optional[str] = None
    description: str
    application: Optional[str] = None
    unit: str = "un"
    stock: float = 0
    stock_min: float = 0
    cost_price: Optional[float] = None
    sale_price: Optional[float] = None
    supplier_id: Optional[int] = None
    is_active: bool = True
    notes: Optional[str] = None


class ProductCreate(ProductBase):
    company_id: int | None = None


class ProductUpdate(BaseModel):
    code: Optional[str] = None
    original_code: Optional[str] = None
    description: Optional[str] = None
    application: Optional[str] = None
    unit: Optional[str] = None
    stock_min: Optional[float] = None
    cost_price: Optional[float] = None
    sale_price: Optional[float] = None
    supplier_id: Optional[int] = None
    is_active: Optional[bool] = None
    notes: Optional[str] = None


class ProductOut(ProductBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
    company_id: int | None = None
    created_at: datetime


class StockMoveIn(BaseModel):
    product_id: int
    move_type: str = "ajuste"
    quantity: float  # positivo=entrada, negativo=saída
    unit_cost: Optional[float] = None
    work_order_id: Optional[int] = None
    quote_id: Optional[int] = None
    supplier_payable_id: Optional[int] = None
    reference: Optional[str] = None
    notes: Optional[str] = None


class StockMovementOut(StockMoveIn):
    model_config = ConfigDict(from_attributes=True)
    id: int
    company_id: int | None = None
    created_at: datetime


class ReservationIn(BaseModel):
    product_id: int
    entity: str  # quote | work_order
    entity_id: int
    quantity: float = Field(default=1, gt=0)
