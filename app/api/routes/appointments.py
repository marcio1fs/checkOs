"""Agendamentos."""
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user, require_permission
from app.models.base import AppointmentStatus, AuditLog
from app.models.appointment import Appointment
from app.models.client import Client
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
    if not db.get(Client, payload.client_id):
        raise HTTPException(404, "Cliente não encontrado")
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
    for field, value in payload.model_dump(exclude_unset=True).items():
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
