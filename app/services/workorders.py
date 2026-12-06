"""Lógica de negócio da Ordem de Serviço e orçamento."""
from datetime import datetime, timezone

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.core.tenancy import require_company_record
from app.models.appointment import Appointment
from app.models.base import QuoteStatus
from app.models.catalog import Mechanic, ServiceItem
from app.models.inventory import Product
from app.models.quote import Quote, QuoteItem
from app.models.workorder import (
    STATUS_FLOW,
    LaborEntry,
    WorkOrder,
    WorkOrderItem,
    WorkOrderStatus,
    WorkOrderType,
)
from app.models.client import Client, Vehicle


def _recalc_totals(entity, items) -> None:
    labor = sum(float(i.total) for i in items if i.kind == "service")
    parts = sum(float(i.total) for i in items if i.kind == "part")
    fees = sum(float(i.total) for i in items if i.kind == "fee")
    discount = float(entity.discount or 0)
    entity.labor_total = labor
    entity.parts_total = parts
    entity.fees_total = fees
    entity.total = max(0, labor + parts + fees - discount)


def build_items(model_cls, items_in, entity_id_attr: str) -> list:
    items = []
    for it in items_in:
        total = float(it.quantity) * float(it.unit_price)
        item = model_cls(
            kind=it.kind,
            description=it.description,
            service_item_id=it.service_item_id,
            product_id=it.product_id,
            quantity=it.quantity,
            unit_price=it.unit_price,
            total=total,
            notes=it.notes,
        )
        setattr(item, entity_id_attr, entity_id_attr and None)  # placeholder
        items.append(item)
    return items


def create_work_order(db: Session, company_id: int, data, user_id: int | None, number: str) -> WorkOrder:
    client = require_company_record(db, Client, data.client_id, company_id, "Cliente")
    vehicle = require_company_record(db, Vehicle, data.vehicle_id, company_id, "Veículo")
    if vehicle and vehicle.client_id != client.id:
        raise HTTPException(400, "O veículo não pertence ao cliente informado")
    require_company_record(db, Quote, data.quote_id, company_id, "Orçamento")
    require_company_record(db, Appointment, data.appointment_id, company_id, "Agendamento")
    require_company_record(db, WorkOrder, data.parent_os_id, company_id, "OS de origem")
    for item in data.items:
        require_company_record(db, ServiceItem, item.service_item_id, company_id, "Serviço")
        require_company_record(db, Product, item.product_id, company_id, "Produto")
    for entry in data.labor_entries:
        require_company_record(db, Mechanic, entry.mechanic_id, company_id, "Mecânico")

    os_obj = WorkOrder(
        company_id=company_id,
        number=number,
        type=data.type or WorkOrderType.normal.value,
        client_id=client.id,
        vehicle_id=vehicle.id if vehicle else None,
        client_name=client.name,
        client_document=client.document,
        client_phone=client.phone,
        vehicle_label=(f"{vehicle.brand} {vehicle.model} {vehicle.year_model}".strip() if vehicle else None),
        vehicle_plate=vehicle.plate if vehicle else None,
        vehicle_odometer=vehicle.odometer if vehicle else None,
        status=data.status or WorkOrderStatus.open.value,
        checklist_in=data.checklist_in or {},
        checklist_out=data.checklist_out or {},
        discount=data.discount or 0,
        fees_total=data.fees_total or 0,
        observations=data.observations,
        notes_internal=data.notes_internal,
        scheduled_for=data.scheduled_for,
        estimated_delivery=data.estimated_delivery,
        warranty_until=data.warranty_until,
        quote_id=data.quote_id,
        appointment_id=data.appointment_id,
        parent_os_id=data.parent_os_id,
        created_by=user_id,
    )
    db.add(os_obj)
    db.flush()

    for it in data.items:
        os_obj.items.append(WorkOrderItem(
            kind=it.kind, description=it.description,
            service_item_id=it.service_item_id, product_id=it.product_id,
            quantity=it.quantity, unit_price=it.unit_price,
            total=float(it.quantity) * float(it.unit_price), notes=it.notes,
        ))
    for le in data.labor_entries:
        os_obj.labor_entries.append(LaborEntry(
            mechanic_id=le.mechanic_id, minutes=le.minutes, description=le.description,
        ))
    _recalc_totals(os_obj, os_obj.items)
    db.commit()
    db.refresh(os_obj)
    return os_obj


def transition_status(db: Session, os_obj: WorkOrder, new_status: str, user_id: int | None) -> WorkOrder:
    if new_status not in STATUS_FLOW:
        raise HTTPException(400, f"Status inválido: {new_status}")
    os_obj.status = new_status
    now = datetime.now(timezone.utc)
    if new_status == WorkOrderStatus.concluded.value:
        os_obj.closed_at = now
    elif new_status == WorkOrderStatus.delivered.value:
        os_obj.delivered_at = now
        os_obj.closed_at = os_obj.closed_at or now
    elif new_status == WorkOrderStatus.cancelled.value:
        os_obj.closed_at = os_obj.closed_at or now
    db.commit()
    db.refresh(os_obj)
    return os_obj


def convert_quote_to_work_order(db: Session, company_id: int, quote: Quote, user_id: int | None, number: str) -> WorkOrder:
    """Converte um orçamento aprovado em Ordem de Serviço."""
    if quote.status != QuoteStatus.approved.value:
        raise HTTPException(400, "Somente orçamentos aprovados podem virar OS")
    data = type("D", (), {
        "client_id": quote.client_id,
        "vehicle_id": quote.vehicle_id,
        "type": "normal",
        "status": "aberta",
        "checklist_in": {},
        "checklist_out": {},
        "discount": quote.discount,
        "fees_total": quote.fees_total,
        "observations": quote.observations,
        "notes_internal": quote.notes_internal,
        "scheduled_for": None,
        "estimated_delivery": None,
        "warranty_until": None,
        "quote_id": quote.id,
        "appointment_id": None,
        "parent_os_id": None,
        "items": [
            type("I", (), {
                "kind": it.kind, "description": it.description,
                "service_item_id": it.service_item_id, "product_id": it.product_id,
                "quantity": it.quantity, "unit_price": it.unit_price,
                "notes": it.notes,
            }) for it in quote.items
        ],
        "labor_entries": [],
    })()
    os_obj = create_work_order(db, company_id, data, user_id, number)
    quote.status = QuoteStatus.approved.value
    quote.work_order_id = os_obj.id
    db.commit()
    return os_obj
