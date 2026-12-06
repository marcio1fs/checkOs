"""Ordem de Serviço (OS)."""
from datetime import date
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.core.security import get_current_user, require_permission
from app.core.tenancy import require_company_record
from app.models.base import AuditLog, Attachment
from app.models.catalog import Mechanic, ServiceItem
from app.models.client import Client, Vehicle
from app.models.inventory import Product
from app.models.workorder import WorkOrder, WorkOrderItem, WorkOrderStatus, WorkOrderType
from app.models.user import User
from app.schemas.common import Message, UploadResult
from app.schemas.workorder import (
    LaborEntryIn,
    WorkOrderCreate,
    WorkOrderItemIn,
    WorkOrderOut,
    WorkOrderUpdate,
)
from app.services.numbering import next_number
from app.services.notifications import notify_whatsapp
from app.services.pdf import work_order_pdf
from app.services.workorders import create_work_order, transition_status
from app.services.uploads import ALLOWED_SIGNATURES, safe_original_filename, save_upload

router = APIRouter(prefix="/work-orders", tags=["work-orders"])


def _audit(db, user, entity, action, detail=None):
    db.add(AuditLog(user_id=user.id if user else None, entity=entity, action=action, detail=detail))


def _serialize(os_obj: WorkOrder) -> WorkOrderOut:
    return WorkOrderOut.model_validate(os_obj)


@router.get("", response_model=list[WorkOrderOut])
def list_work_orders(
    status: str | None = None,
    client_id: int | None = None,
    search: str | None = None,
    db: Session = Depends(get_db),
    user: User = Depends(require_permission("workorders.view")),
):
    stmt = select(WorkOrder).where(WorkOrder.company_id == user.company_id)
    if status:
        stmt = stmt.where(WorkOrder.status == status)
    if client_id:
        stmt = stmt.where(WorkOrder.client_id == client_id)
    if search:
        stmt = stmt.where(WorkOrder.number.ilike(f"%{search}%"))
    return [_serialize(o) for o in db.execute(stmt.order_by(WorkOrder.created_at.desc())).scalars().all()]


@router.get("/{os_id}", response_model=WorkOrderOut)
def get_work_order(os_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    o = db.get(WorkOrder, os_id)
    if not o or o.company_id != user.company_id:
        raise HTTPException(404, "OS não encontrada")
    return o


@router.post("", response_model=WorkOrderOut)
def create_work_order_route(
    payload: WorkOrderCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_permission("workorders.create")),
):
    number = next_number(db, "work_order", date.today().year)
    o = create_work_order(db, user.company_id, payload, user.id, number)
    _audit(db, user, "work_order", "create", {"number": number})
    db.commit()
    db.refresh(o)
    return o


@router.put("/{os_id}", response_model=WorkOrderOut)
def update_work_order(
    os_id: int,
    payload: WorkOrderUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_permission("workorders.update")),
):
    o = db.get(WorkOrder, os_id)
    if not o or o.company_id != user.company_id:
        raise HTTPException(404, "OS não encontrada")
    updates = payload.model_dump(exclude_unset=True)
    client_id = updates.get("client_id", o.client_id)
    client = require_company_record(db, Client, client_id, user.company_id, "Cliente")
    if client is None:
        raise HTTPException(400, "A OS deve ter um cliente")
    vehicle_id = updates.get("vehicle_id", o.vehicle_id)
    vehicle = require_company_record(db, Vehicle, vehicle_id, user.company_id, "Veículo")
    if vehicle and vehicle.client_id != client.id:
        raise HTTPException(400, "O veículo não pertence ao cliente informado")
    require_company_record(db, WorkOrder, updates.get("parent_os_id", o.parent_os_id), user.company_id, "OS de origem")
    for field, value in updates.items():
        setattr(o, field, value)
    if "client_id" in updates:
        o.client_name = client.name
        o.client_document = client.document
        o.client_phone = client.phone
    if "vehicle_id" in updates:
        o.vehicle_label = f"{vehicle.brand} {vehicle.model} {vehicle.year_model}".strip() if vehicle else None
        o.vehicle_plate = vehicle.plate if vehicle else None
        o.vehicle_odometer = vehicle.odometer if vehicle else None
    _audit(db, user, "work_order", "update", {"os_id": os_id})
    db.commit()
    db.refresh(o)
    return o


@router.post("/{os_id}/status", response_model=WorkOrderOut)
def change_status(
    os_id: int,
    status: str = Form(...),
    db: Session = Depends(get_db),
    user: User = Depends(require_permission("workorders.update_status")),
):
    o = db.get(WorkOrder, os_id)
    if not o or o.company_id != user.company_id:
        raise HTTPException(404, "OS não encontrada")
    o = transition_status(db, o, status, user.id)
    _audit(db, user, "work_order", "status", {"os_id": os_id, "status": status})
    db.commit()
    db.refresh(o)
    # Notifica cliente quando a OS é concluída/entregue
    if status in (WorkOrderStatus.concluded.value, WorkOrderStatus.delivered.value):
        from app.models.client import Client as C
        from app.services.notifications import notify_whatsapp as nw
        cl = db.get(C, o.client_id)
        if cl:
            nw(db, o.company_id, cl.whatsapp or cl.phone,
               f"Sua OS nº {o.number} está {status}. " + ("Veículo pronto para retirada!" if status == "entregue" else ""),
               entity="work_order", entity_id=o.id)
    return o


@router.post("/{os_id}/items", response_model=Message)
def add_item(os_id: int, payload: WorkOrderItemIn, db: Session = Depends(get_db), user: User = Depends(require_permission("workorders.update"))):
    o = db.get(WorkOrder, os_id)
    if not o or o.company_id != user.company_id:
        raise HTTPException(404, "OS não encontrada")
    require_company_record(db, ServiceItem, payload.service_item_id, user.company_id, "Serviço")
    require_company_record(db, Product, payload.product_id, user.company_id, "Produto")
    o.items.append(WorkOrderItem(
        kind=payload.kind, description=payload.description,
        service_item_id=payload.service_item_id, product_id=payload.product_id,
        quantity=payload.quantity, unit_price=payload.unit_price,
        total=payload.quantity * payload.unit_price, notes=payload.notes,
    ))
    _recalc(o)
    db.commit()
    return Message(message="Item adicionado")


@router.post("/{os_id}/labor", response_model=Message)
def add_labor(os_id: int, payload: LaborEntryIn, db: Session = Depends(get_db), user: User = Depends(require_permission("workorders.add_labor"))):
    o = db.get(WorkOrder, os_id)
    if not o or o.company_id != user.company_id:
        raise HTTPException(404, "OS não encontrada")
    require_company_record(db, Mechanic, payload.mechanic_id, user.company_id, "Mecânico")
    from app.models.workorder import LaborEntry
    o.labor_entries.append(LaborEntry(
        mechanic_id=payload.mechanic_id, minutes=payload.minutes, description=payload.description,
    ))
    db.commit()
    return Message(message="Tempo registrado")


def _recalc(o: WorkOrder) -> None:
    from app.services.workorders import _recalc_totals
    _recalc_totals(o, o.items)


@router.post("/{os_id}/attachments", response_model=UploadResult)
async def add_attachment(
    os_id: int,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    user: User = Depends(require_permission("workorders.add_attachment")),
):
    o = db.get(WorkOrder, os_id)
    if not o or o.company_id != user.company_id:
        raise HTTPException(404, "OS não encontrada")
    dest, content_type = await save_upload(file, Path(settings.upload_dir))
    att = Attachment(company_id=o.company_id, filename=safe_original_filename(file.filename), path=str(dest),
                     content_type=content_type, entity="work_order", entity_id=o.id)
    db.add(att)
    db.commit()
    db.refresh(att)
    return UploadResult(id=att.id, filename=att.filename, path=att.path, content_type=content_type)


@router.post("/{os_id}/pdf")
def os_to_pdf(os_id: int, db: Session = Depends(get_db), user: User = Depends(require_permission("workorders.view"))):
    o = db.get(WorkOrder, os_id)
    if not o or o.company_id != user.company_id:
        raise HTTPException(404, "OS não encontrada")
    path = work_order_pdf(o, None)
    return {"message": "PDF gerado", "path": path}


@router.post("/{os_id}/signature", response_model=Message)
async def sign_work_order(
    os_id: int,
    kind: str = Form("saída"),  # entrada | saída
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    user: User = Depends(require_permission("workorders.update")),
):
    o = db.get(WorkOrder, os_id)
    if not o or o.company_id != user.company_id:
        raise HTTPException(404, "OS não encontrada")
    dest, _ = await save_upload(
        file, Path(settings.upload_dir),
        allowed_types=ALLOWED_SIGNATURES,
    )
    if kind == "entrada":
        o.signature_in_path = str(dest)
    else:
        o.signature_out_path = str(dest)
    db.commit()
    return Message(message="Assinatura registrada")


@router.post("/from-appointment/{a_id}", response_model=WorkOrderOut)
def from_appointment(a_id: int, db: Session = Depends(get_db), user: User = Depends(require_permission("workorders.create"))):
    from app.models.appointment import Appointment
    a = db.get(Appointment, a_id)
    if not a or a.company_id != user.company_id:
        raise HTTPException(404, "Agendamento não encontrado")
    number = next_number(db, "work_order", date.today().year)
    data = WorkOrderCreate(
        company_id=user.company_id,
        client_id=a.client_id,
        vehicle_id=a.vehicle_id,
        observations=a.notes,
        appointment_id=a.id,
        scheduled_for=a.start_at,
    )
    o = create_work_order(db, user.company_id, data, user.id, number)
    a.work_order_id = o.id
    _audit(db, user, "work_order", "from_appointment", {"appointment_id": a_id, "number": number})
    db.commit()
    db.refresh(o)
    return o
