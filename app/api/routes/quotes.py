"""Orçamentos."""
from datetime import date, datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user, require_permission
from app.core.tenancy import require_company_record
from app.models.base import AuditLog, QuoteStatus
from app.models.client import Client, Vehicle
from app.models.catalog import ServiceItem
from app.models.inventory import Product
from app.models.quote import Quote, QuoteItem
from app.models.user import User
from app.schemas.common import Message
from app.schemas.quote import QuoteCreate, QuoteOut, QuoteUpdate
from app.services.numbering import next_number
from app.services.notifications import notify_whatsapp
from app.services.pdf import quote_pdf
from app.services.workorders import convert_quote_to_work_order

router = APIRouter(prefix="/quotes", tags=["quotes"])


def _audit(db, user, entity, action, detail=None):
    db.add(AuditLog(user_id=user.id if user else None, entity=entity, action=action, detail=detail))


def _recalc(quote: Quote) -> None:
    labor = sum(float(i.total) for i in quote.items if i.kind == "service")
    parts = sum(float(i.total) for i in quote.items if i.kind == "part")
    fees = sum(float(i.total) for i in quote.items if i.kind == "fee")
    quote.labor_total = labor
    quote.parts_total = parts
    quote.fees_total = fees
    quote.total = max(0, labor + parts + fees - float(quote.discount or 0))


@router.get("", response_model=list[QuoteOut])
def list_quotes(
    status: str | None = None,
    db: Session = Depends(get_db),
    user: User = Depends(require_permission("quotes.view")),
):
    stmt = select(Quote).where(Quote.company_id == user.company_id)
    if status:
        stmt = stmt.where(Quote.status == status)
    return db.execute(stmt.order_by(Quote.created_at.desc())).scalars().all()


@router.get("/{quote_id}", response_model=QuoteOut)
def get_quote(quote_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    q = db.get(Quote, quote_id)
    if not q or q.company_id != user.company_id:
        raise HTTPException(404, "Orçamento não encontrado")
    return q


@router.post("", response_model=QuoteOut)
def create_quote(
    payload: QuoteCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_permission("quotes.create")),
):
    client = require_company_record(db, Client, payload.client_id, user.company_id, "Cliente")
    vehicle = require_company_record(db, Vehicle, payload.vehicle_id, user.company_id, "Veículo")
    if vehicle and vehicle.client_id != client.id:
        raise HTTPException(400, "O veículo não pertence ao cliente informado")
    for item in payload.items:
        require_company_record(db, ServiceItem, item.service_item_id, user.company_id, "Serviço")
        require_company_record(db, Product, item.product_id, user.company_id, "Produto")
    number = next_number(db, "quote", date.today().year)
    quote = Quote(
        company_id=user.company_id,
        number=number,
        client_id=payload.client_id,
        vehicle_id=payload.vehicle_id,
        valid_until=payload.valid_until,
        status=payload.status or QuoteStatus.draft.value,
        discount=payload.discount,
        fees_total=payload.fees_total,
        observations=payload.observations,
        notes_internal=payload.notes_internal,
        created_by=user.id,
    )
    quote.client_name = client.name
    quote.vehicle_label = (f"{vehicle.brand} {vehicle.model} {vehicle.year_model}".strip() if vehicle else None)
    db.add(quote)
    db.flush()
    for it in payload.items:
        quote.items.append(QuoteItem(
            kind=it.kind, description=it.description,
            service_item_id=it.service_item_id, product_id=it.product_id,
            quantity=it.quantity, unit_price=it.unit_price,
            total=float(it.quantity) * float(it.unit_price), notes=it.notes,
        ))
    _recalc(quote)
    _audit(db, user, "quote", "create", {"number": number})
    db.commit()
    db.refresh(quote)
    return quote


@router.put("/{quote_id}", response_model=QuoteOut)
def update_quote(
    quote_id: int,
    payload: QuoteUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_permission("quotes.update")),
):
    q = db.get(Quote, quote_id)
    if not q or q.company_id != user.company_id:
        raise HTTPException(404, "Orçamento não encontrado")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(q, field, value)
    if payload.status and payload.status != QuoteStatus.draft.value and not q.sent_at:
        q.sent_at = datetime.now(timezone.utc)
    _recalc(q)
    _audit(db, user, "quote", "update", {"quote_id": quote_id})
    db.commit()
    db.refresh(q)
    return q


@router.post("/{quote_id}/send", response_model=Message)
def send_quote(quote_id: int, db: Session = Depends(get_db), user: User = Depends(require_permission("quotes.update"))):
    q = db.get(Quote, quote_id)
    if not q or q.company_id != user.company_id:
        raise HTTPException(404, "Orçamento não encontrado")
    client = db.get(Client, q.client_id)
    body = f"Prezado(a) {client.name}, seu orçamento nº {q.number} está pronto. Valor total: R$ {q.total}. Validade até {q.valid_until}."
    notification = notify_whatsapp(db, q.company_id, client.whatsapp or client.phone, body, entity="quote", entity_id=q.id)
    if not notification.is_sent:
        return Message(message="Orçamento registrado, mas a notificação ainda não foi enviada")
    q.status = QuoteStatus.sent.value
    q.sent_at = datetime.now(timezone.utc)
    db.commit()
    return Message(message="Orçamento enviado")


@router.post("/{quote_id}/approve", response_model=Message)
def approve_quote(quote_id: int, db: Session = Depends(get_db), user: User = Depends(require_permission("quotes.update"))):
    q = db.get(Quote, quote_id)
    if not q or q.company_id != user.company_id:
        raise HTTPException(404, "Orçamento não encontrado")
    q.status = QuoteStatus.approved.value
    _audit(db, user, "quote", "approve", {"quote_id": quote_id})
    db.commit()
    return Message(message="Orçamento aprovado")


@router.post("/{quote_id}/pdf")
def quote_to_pdf(quote_id: int, db: Session = Depends(get_db), user: User = Depends(require_permission("quotes.view"))):
    q = db.get(Quote, quote_id)
    if not q or q.company_id != user.company_id:
        raise HTTPException(404, "Orçamento não encontrado")
    path = quote_pdf(q, None)
    return {"message": "PDF gerado", "path": path}


@router.post("/{quote_id}/convert", response_model=Message)
def convert_quote(quote_id: int, db: Session = Depends(get_db), user: User = Depends(require_permission("quotes.update"))):
    q = db.get(Quote, quote_id)
    if not q or q.company_id != user.company_id:
        raise HTTPException(404, "Orçamento não encontrado")
    number = next_number(db, "work_order", date.today().year)
    os_obj = convert_quote_to_work_order(db, q.company_id, q, user.id, number)
    _audit(db, user, "quote", "convert_to_os", {"quote_id": quote_id, "os": os_obj.number})
    return Message(message=f"Ordem de Serviço {os_obj.number} gerada")
