"""Orçamentos e itens (serviços + peças)."""
from datetime import date, datetime

from sqlalchemy import JSON, Date, DateTime, ForeignKey, Integer, Numeric, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import QuoteStatus

MONEY = Numeric(14, 2)


class Quote(Base):
    __tablename__ = "quotes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    company_id: Mapped[int] = mapped_column(ForeignKey("companies.id"), nullable=False)
    number: Mapped[str] = mapped_column(String(40), nullable=False, index=True)
    client_id: Mapped[int] = mapped_column(ForeignKey("clients.id"), nullable=False)
    vehicle_id: Mapped[int | None] = mapped_column(ForeignKey("vehicles.id"))
    # snapshot dos dados no momento da criação
    client_name: Mapped[str] = mapped_column(String(160))
    vehicle_label: Mapped[str | None] = mapped_column(String(200))
    status: Mapped[str] = mapped_column(String(20), default=QuoteStatus.draft.value)
    valid_until: Mapped[date | None] = mapped_column(Date)  # validade do orçamento
    labor_total: Mapped[float] = mapped_column(MONEY, default=0)
    parts_total: Mapped[float] = mapped_column(MONEY, default=0)
    fees_total: Mapped[float] = mapped_column(MONEY, default=0)
    discount: Mapped[float] = mapped_column(MONEY, default=0)
    total: Mapped[float] = mapped_column(MONEY, default=0)
    observations: Mapped[str | None] = mapped_column(Text)
    notes_internal: Mapped[str | None] = mapped_column(Text)  # observação interna
    sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), onupdate=func.now())

    items: Mapped[list["QuoteItem"]] = relationship(
        back_populates="quote", cascade="all, delete-orphan"
    )
    work_order_id: Mapped[int | None] = mapped_column(
        ForeignKey("work_orders.id", use_alter=True, name="fk_quotes_work_order_id")
    )  # OS gerada a partir deste orçamento


class QuoteItem(Base):
    __tablename__ = "quote_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    quote_id: Mapped[int] = mapped_column(ForeignKey("quotes.id"), nullable=False)
    kind: Mapped[str] = mapped_column(String(20), default="service")  # service | part | fee
    description: Mapped[str] = mapped_column(String(200), nullable=False)
    service_item_id: Mapped[int | None] = mapped_column(ForeignKey("service_items.id"))
    product_id: Mapped[int | None] = mapped_column(ForeignKey("products.id"))
    quantity: Mapped[float] = mapped_column(default=1)
    unit_price: Mapped[float] = mapped_column(MONEY, default=0)
    total: Mapped[float] = mapped_column(MONEY, default=0)
    notes: Mapped[str | None] = mapped_column(Text)

    quote: Mapped[Quote] = relationship(back_populates="items")
