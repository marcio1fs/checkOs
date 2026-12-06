"""Controle de estoque: produtos, movimentações e reservas."""
from datetime import datetime

from sqlalchemy import JSON, DateTime, ForeignKey, Integer, Numeric, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import MoveType

MONEY = Numeric(14, 2)


class Product(Base):
    __tablename__ = "products"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    company_id: Mapped[int] = mapped_column(ForeignKey("companies.id"), nullable=False)
    code: Mapped[str] = mapped_column(String(60), nullable=False)  # código interno
    original_code: Mapped[str | None] = mapped_column(String(80))  # código original/fabricante
    description: Mapped[str] = mapped_column(String(200), nullable=False)
    application: Mapped[str | None] = mapped_column(String(300))  # aplicação/modelos
    unit: Mapped[str] = mapped_column(String(20), default="un")
    stock: Mapped[float] = mapped_column(Numeric(14, 2), default=0)
    stock_min: Mapped[float] = mapped_column(Numeric(14, 2), default=0)
    cost_price: Mapped[float | None] = mapped_column(MONEY)
    sale_price: Mapped[float | None] = mapped_column(MONEY)
    supplier_id: Mapped[int | None] = mapped_column(ForeignKey("suppliers.id"))
    is_active: Mapped[bool] = mapped_column(default=True)
    notes: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    movements: Mapped[list["StockMovement"]] = relationship(
        back_populates="product", cascade="all, delete-orphan"
    )


class StockMovement(Base):
    __tablename__ = "stock_movements"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    company_id: Mapped[int] = mapped_column(ForeignKey("companies.id"), nullable=False)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"), nullable=False)
    move_type: Mapped[str] = mapped_column(String(30), default=MoveType.adjustment.value)
    quantity: Mapped[float] = mapped_column(Numeric(14, 2), default=0)  # positivo=entrada, negativo=saída
    unit_cost: Mapped[float | None] = mapped_column(MONEY)
    work_order_id: Mapped[int | None] = mapped_column(ForeignKey("work_orders.id"))
    quote_id: Mapped[int | None] = mapped_column(ForeignKey("quotes.id"))
    supplier_payable_id: Mapped[int | None] = mapped_column(ForeignKey("supplier_payables.id"))
    reference: Mapped[str | None] = mapped_column(String(120))  # nota/documento
    notes: Mapped[str | None] = mapped_column(Text)
    created_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    product: Mapped[Product] = relationship(back_populates="movements")


class StockReservation(Base):
    """Reserva de peça para uma OS/orçamento (sobre o estoque disponível)."""

    __tablename__ = "stock_reservations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    company_id: Mapped[int] = mapped_column(ForeignKey("companies.id"), nullable=False)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"), nullable=False)
    entity: Mapped[str] = mapped_column(String(20), nullable=False)  # quote | work_order
    entity_id: Mapped[int] = mapped_column(Integer, nullable=False)
    quantity: Mapped[float] = mapped_column(Numeric(14, 2), default=1)
    is_consumed: Mapped[bool] = mapped_column(default=False)  # se liberado/usado
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
