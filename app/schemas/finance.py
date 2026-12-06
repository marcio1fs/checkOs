"""Schemas do módulo financeiro."""
from datetime import date, datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict


class SupplierBase(BaseModel):
    name: str
    document: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    address: Optional[str] = None
    notes: Optional[str] = None
    is_active: bool = True


class SupplierCreate(SupplierBase):
    company_id: int | None = None


class SupplierOut(SupplierBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
    company_id: int | None = None


class BankAccountBase(BaseModel):
    name: str
    kind: str = "banco"
    bank_name: Optional[str] = None
    agency: Optional[str] = None
    account: Optional[str] = None
    initial_balance: float = 0
    is_active: bool = True


class BankAccountCreate(BankAccountBase):
    company_id: int | None = None


class BankAccountOut(BankAccountBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
    company_id: int | None = None
    current_balance: float


class CustomerReceivableBase(BaseModel):
    client_id: int
    work_order_id: Optional[int] = None
    quote_id: Optional[int] = None
    number: Optional[str] = None
    description: str = "Faturamento de OS"
    amount: float
    due_date: Optional[date] = None


class CustomerReceivableCreate(CustomerReceivableBase):
    company_id: int | None = None


class CustomerReceivableOut(CustomerReceivableBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
    company_id: int | None = None
    paid_amount: float
    status: str
    issue_date: date
    created_at: datetime


class SupplierPayableBase(BaseModel):
    supplier_id: Optional[int] = None
    description: str
    document: Optional[str] = None
    amount: float
    due_date: Optional[date] = None
    notes: Optional[str] = None


class SupplierPayableCreate(SupplierPayableBase):
    company_id: int | None = None


class SupplierPayableOut(SupplierPayableBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
    company_id: int | None = None
    paid_amount: float
    status: str
    issue_date: date
    created_at: datetime


class PaymentIn(BaseModel):
    kind: Optional[str] = None  # receivable | payable (injetado pela rota)
    entity_id: Optional[int] = None  # injetado pela rota
    amount: float
    method: str = "dinheiro"
    account_id: Optional[int] = None
    received_at: Optional[datetime] = None
    notes: Optional[str] = None


class PaymentOut(PaymentIn):
    model_config = ConfigDict(from_attributes=True)
    id: int
    company_id: int | None = None
    created_at: datetime


class CashMovementIn(BaseModel):
    account_id: Optional[int] = None
    kind: str  # entrada | saída
    description: str
    amount: float
    date: Optional[date] = None
