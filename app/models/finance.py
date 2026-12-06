"""Módulo financeiro: contas a receber, a pagar, formas de pagamento, caixa/banco."""
from datetime import date, datetime

from sqlalchemy import JSON, Date, DateTime, ForeignKey, Integer, Numeric, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import PayableStatus, PaymentMethod, PaymentStatus, ReceivableStatus

MONEY = Numeric(14, 2)


class Supplier(Base):
    __tablename__ = "suppliers"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    company_id: Mapped[int] = mapped_column(ForeignKey("companies.id"), nullable=False)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    document: Mapped[str | None] = mapped_column(String(20))  # CNPJ/CPF
    email: Mapped[str | None] = mapped_column(String(200))
    phone: Mapped[str | None] = mapped_column(String(30))
    address: Mapped[str | None] = mapped_column(String(300))
    notes: Mapped[str | None] = mapped_column(Text)
    is_active: Mapped[bool] = mapped_column(default=True)


class BankAccount(Base):
    """Conta bancária / caixa da empresa."""

    __tablename__ = "bank_accounts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    company_id: Mapped[int] = mapped_column(ForeignKey("companies.id"), nullable=False)
    name: Mapped[str] = mapped_column(String(80), nullable=False)
    kind: Mapped[str] = mapped_column(String(20), default="banco")  # banco | caixa | carteira
    bank_name: Mapped[str | None] = mapped_column(String(80))
    agency: Mapped[str | None] = mapped_column(String(40))
    account: Mapped[str | None] = mapped_column(String(40))
    initial_balance: Mapped[float] = mapped_column(MONEY, default=0)
    current_balance: Mapped[float] = mapped_column(MONEY, default=0)
    is_active: Mapped[bool] = mapped_column(default=True)


class CustomerReceivable(Base):
    """Conta a receber vinculada a uma OS (e, opcionalmente, orçamento)."""

    __tablename__ = "customer_receivables"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    company_id: Mapped[int] = mapped_column(ForeignKey("companies.id"), nullable=False)
    client_id: Mapped[int] = mapped_column(ForeignKey("clients.id"), nullable=False)
    work_order_id: Mapped[int | None] = mapped_column(ForeignKey("work_orders.id"))
    quote_id: Mapped[int | None] = mapped_column(ForeignKey("quotes.id"))
    number: Mapped[str | None] = mapped_column(String(40))
    description: Mapped[str] = mapped_column(String(200), default="Faturamento de OS")
    amount: Mapped[float] = mapped_column(MONEY, default=0)
    paid_amount: Mapped[float] = mapped_column(MONEY, default=0)
    status: Mapped[str] = mapped_column(String(20), default=ReceivableStatus.open.value)
    issue_date: Mapped[date] = mapped_column(Date, server_default=func.current_date())
    due_date: Mapped[date | None] = mapped_column(Date)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class SupplierPayable(Base):
    """Conta a pagar (fornecedor ou despesa)."""

    __tablename__ = "supplier_payables"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    company_id: Mapped[int] = mapped_column(ForeignKey("companies.id"), nullable=False)
    supplier_id: Mapped[int | None] = mapped_column(ForeignKey("suppliers.id"))
    description: Mapped[str] = mapped_column(String(200), nullable=False)
    document: Mapped[str | None] = mapped_column(String(60))  # nota fiscal etc.
    amount: Mapped[float] = mapped_column(MONEY, default=0)
    paid_amount: Mapped[float] = mapped_column(MONEY, default=0)
    status: Mapped[str] = mapped_column(String(20), default=PayableStatus.open.value)
    issue_date: Mapped[date] = mapped_column(Date, server_default=func.current_date())
    due_date: Mapped[date | None] = mapped_column(Date)
    notes: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Payment(Base):
    """Registro de pagamento (entrada de recebível ou saída de pagável)."""

    __tablename__ = "payments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    company_id: Mapped[int] = mapped_column(ForeignKey("companies.id"), nullable=False)
    kind: Mapped[str] = mapped_column(String(20), nullable=False)  # receivable | payable
    entity_id: Mapped[int] = mapped_column(Integer, nullable=False)
    amount: Mapped[float] = mapped_column(MONEY, default=0)
    method: Mapped[str] = mapped_column(String(30), default=PaymentMethod.cash.value)
    account_id: Mapped[int | None] = mapped_column(ForeignKey("bank_accounts.id"))
    received_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    notes: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class CashMovement(Base):
    """Movimento de caixa/banco para fluxo de caixa."""

    __tablename__ = "cash_movements"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    company_id: Mapped[int] = mapped_column(ForeignKey("companies.id"), nullable=False)
    account_id: Mapped[int | None] = mapped_column(ForeignKey("bank_accounts.id"))
    kind: Mapped[str] = mapped_column(String(20), nullable=False)  # entrada | saída
    description: Mapped[str] = mapped_column(String(200), nullable=False)
    amount: Mapped[float] = mapped_column(MONEY, default=0)
    date: Mapped[date] = mapped_column(Date, server_default=func.current_date())
    payment_id: Mapped[int | None] = mapped_column(ForeignKey("payments.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class PurchaseOrder(Base):
    """Pedido de compra a fornecedor (entrada de peças/insumos)."""

    __tablename__ = "purchase_orders"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    company_id: Mapped[int] = mapped_column(ForeignKey("companies.id"), nullable=False)
    supplier_id: Mapped[int] = mapped_column(ForeignKey("suppliers.id"), nullable=False)
    number: Mapped[str | None] = mapped_column(String(40))
    status: Mapped[str] = mapped_column(String(20), default="aberto")  # aberto | recebido | cancelado
    items: Mapped[list | None] = mapped_column(JSON, default=list)  # [{product_id, qty, cost}]
    total: Mapped[float] = mapped_column(MONEY, default=0)
    expected_date: Mapped[date | None] = mapped_column(Date)
    notes: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
