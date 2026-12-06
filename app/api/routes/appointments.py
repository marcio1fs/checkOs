"""Agendamentos."""
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user, require_permission
from app.core.tenancy import require_company_record
from app.models.base import AppointmentStatus, AuditLog
from app.models.appointment import Appointment
from app.models.catalog import Box, Mechanic
from app.models.client import Client, Vehicle
from app.models.user import User
from app.schemas.appointment import AppointmentCreate, AppointmentOut, AppointmentUpdate
from app.schemas.common import Message

router = APIRouter(prefix="/appointments", tags=["appointments"])


def _audit(db, user, entity, action, detail=None):
    db.add(AuditLog(user_id=user.id if user else None, entity=entity, action=action, detail=detail))


@router.get("", response_model=list[AppointmentOut])
def list_appointments(
    from_date: datetime | None = None,
    to_date: datetime | None = None,
    db: Session = Depends(get_db),
    user: User = Depends(require_permission("appointments.view")),
):
    stmt = select(Appointment).where(Appointment.company_id == user.company_id)
    if from_date:
        stmt = stmt.where(Appointment.start_at >= from_date)
    if to_date:
        stmt = stmt.where(Appointment.start_at <= to_date)
    return db.execute(stmt.order_by(Appointment.start_at.desc())).scalars().all()


@router.get("/{a_id}", response_model=AppointmentOut)
def get_appointment(a_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    a = db.get(Appointment, a_id)
    if not a or a.company_id != user.company_id:
        raise HTTPException(404, "Agendamento não encontrado")
    return a


@router.post("", response_model=AppointmentOut)
def create_appointment(
    payload: AppointmentCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_permission("appointments.create")),
):
    client = require_company_record(db, Client, payload.client_id, user.company_id, "Cliente")
    vehicle = require_company_record(db, Vehicle, payload.vehicle_id, user.company_id, "Veículo")
    if vehicle and vehicle.client_id != client.id:
        raise HTTPException(400, "O veículo não pertence ao cliente informado")
    require_company_record(db, Mechanic, payload.mechanic_id, user.company_id, "Mecânico")
    require_company_record(db, Box, payload.box_id, user.company_id, "Box")
    payload.company_id = user.company_id
    a = Appointment(**payload.model_dump())
    db.add(a)
    _audit(db, user, "appointment", "create", {"id": a.id})
    db.commit()
    db.refresh(a)
    return a


@router.put("/{a_id}", response_model=AppointmentOut)
def update_appointment(
    a_id: int,
    payload: AppointmentUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_permission("appointments.update")),
):
    a = db.get(Appointment, a_id)
    if not a or a.company_id != user.company_id:
        raise HTTPException(404, "Agendamento não encontrado")
    updates = payload.model_dump(exclude_unset=True)
    client_id = updates.get("client_id", a.client_id)
    client = require_company_record(db, Client, client_id, user.company_id, "Cliente")
    if client is None:
        raise HTTPException(400, "Agendamento deve ter um cliente")
    vehicle_id = updates.get("vehicle_id", a.vehicle_id)
    vehicle = require_company_record(db, Vehicle, vehicle_id, user.company_id, "Veículo")
    if vehicle and vehicle.client_id != client.id:
        raise HTTPException(400, "O veículo não pertence ao cliente informado")
    require_company_record(db, Mechanic, updates.get("mechanic_id", a.mechanic_id), user.company_id, "Mecânico")
    require_company_record(db, Box, updates.get("box_id", a.box_id), user.company_id, "Box")
    for field, value in updates.items():
        setattr(a, field, value)
    db.commit()
    db.refresh(a)
    return a


@router.post("/{a_id}/confirm", response_model=Message)
def confirm_appointment(a_id: int, db: Session = Depends(get_db), user: User = Depends(require_permission("appointments.update"))):
    a = db.get(Appointment, a_id)
    if not a or a.company_id != user.company_id:
        raise HTTPException(404, "Agendamento não encontrado")
    a.status = AppointmentStatus.confirmed.value
    a.confirmed_at = datetime.now(timezone.utc)
    db.commit()
    return Message(message="Agendamento confirmado")


@router.post("/{a_id}/cancel", response_model=Message)
def cancel_appointment(a_id: int, db: Session = Depends(get_db), user: User = Depends(require_permission("appointments.update"))):
    a = db.get(Appointment, a_id)
    if not a or a.company_id != user.company_id:
        raise HTTPException(404, "Agendamento não encontrado")
    a.status = AppointmentStatus.cancelled.value
    db.commit()
    return Message(message="Agendamento cancelado")
