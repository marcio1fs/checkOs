"""Clientes e veículos."""
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.core.security import get_current_user, require_permission
from app.core.tenancy import require_company_record
from app.models.base import AuditLog, Attachment
from app.models.client import Client, Vehicle
from app.models.user import User
from app.schemas.client import ClientCreate, ClientOut, ClientUpdate, VehicleCreate, VehicleOut, VehicleUpdate
from app.schemas.common import UploadResult
from app.services.uploads import ALLOWED_SIGNATURES, safe_original_filename, save_upload

router = APIRouter(tags=["clients"])


def _audit(db, user, entity, action, detail=None):
    db.add(AuditLog(user_id=user.id if user else None, entity=entity, action=action, detail=detail))


# --- Clientes --------------------------------------------------------------

@router.get("/clients", response_model=list[ClientOut])
def list_clients(
    search: str | None = None,
    db: Session = Depends(get_db),
    user: User = Depends(require_permission("clients.view")),
):
    stmt = select(Client).where(Client.company_id == user.company_id)
    if search:
        stmt = stmt.where(Client.name.ilike(f"%{search}%"))
    return db.execute(stmt.order_by(Client.name)).scalars().all()


@router.get("/clients/{client_id}", response_model=ClientOut)
def get_client(client_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    c = db.get(Client, client_id)
    if not c or c.company_id != user.company_id:
        raise HTTPException(404, "Cliente não encontrado")
    return c


@router.post("/clients", response_model=ClientOut)
def create_client(
    payload: ClientCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_permission("clients.create")),
):
    payload.company_id = user.company_id
    c = Client(**payload.model_dump())
    db.add(c)
    _audit(db, user, "client", "create", {"name": c.name})
    db.commit()
    db.refresh(c)
    return c


@router.put("/clients/{client_id}", response_model=ClientOut)
def update_client(
    client_id: int,
    payload: ClientUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_permission("clients.update")),
):
    c = db.get(Client, client_id)
    if not c or c.company_id != user.company_id:
        raise HTTPException(404, "Cliente não encontrado")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(c, field, value)
    _audit(db, user, "client", "update", {"client_id": client_id})
    db.commit()
    db.refresh(c)
    return c


@router.delete("/clients/{client_id}")
def delete_client(client_id: int, db: Session = Depends(get_db), user: User = Depends(require_permission("clients.delete"))):
    c = db.get(Client, client_id)
    if not c or c.company_id != user.company_id:
        raise HTTPException(404, "Cliente não encontrado")
    c.is_active = False
    db.commit()
    return {"message": "Cliente desativado"}


# --- Veículos --------------------------------------------------------------

@router.get("/vehicles", response_model=list[VehicleOut])
def list_vehicles(
    client_id: int | None = None,
    db: Session = Depends(get_db),
    user: User = Depends(require_permission("vehicles.view")),
):
    stmt = select(Vehicle).where(Vehicle.company_id == user.company_id)
    if client_id:
        stmt = stmt.where(Vehicle.client_id == client_id)
    return db.execute(stmt.order_by(Vehicle.plate)).scalars().all()


@router.get("/vehicles/{vehicle_id}", response_model=VehicleOut)
def get_vehicle(vehicle_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    v = db.get(Vehicle, vehicle_id)
    if not v or v.company_id != user.company_id:
        raise HTTPException(404, "Veículo não encontrado")
    return v


@router.post("/vehicles", response_model=VehicleOut)
def create_vehicle(
    payload: VehicleCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_permission("vehicles.create")),
):
    payload.company_id = user.company_id
    require_company_record(db, Client, payload.client_id, user.company_id, "Cliente")
    v = Vehicle(**payload.model_dump())
    db.add(v)
    _audit(db, user, "vehicle", "create", {"plate": v.plate})
    db.commit()
    db.refresh(v)
    return v


@router.put("/vehicles/{vehicle_id}", response_model=VehicleOut)
def update_vehicle(
    vehicle_id: int,
    payload: VehicleUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_permission("vehicles.update")),
):
    v = db.get(Vehicle, vehicle_id)
    if not v or v.company_id != user.company_id:
        raise HTTPException(404, "Veículo não encontrado")
    updates = payload.model_dump(exclude_unset=True)
    if "client_id" in updates:
        require_company_record(db, Client, updates["client_id"], user.company_id, "Cliente")
    for field, value in updates.items():
        setattr(v, field, value)
    _audit(db, user, "vehicle", "update", {"vehicle_id": vehicle_id})
    db.commit()
    db.refresh(v)
    return v


@router.post("/vehicles/{vehicle_id}/photos", response_model=UploadResult)
async def upload_vehicle_photo(
    vehicle_id: int,
    kind: str = Form("entrada"),
    note: str | None = Form(None),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    user: User = Depends(require_permission("vehicles.update")),
):
    v = db.get(Vehicle, vehicle_id)
    if not v or v.company_id != user.company_id:
        raise HTTPException(404, "Veículo não encontrado")
    dest, content_type = await save_upload(
        file, Path(settings.upload_dir),
        allowed_types=ALLOWED_SIGNATURES,
    )
    original_filename = safe_original_filename(file.filename)
    from app.models.client import VehiclePhoto
    photo = VehiclePhoto(vehicle_id=vehicle_id, kind=kind, filename=original_filename, path=str(dest), note=note)
    db.add(photo)
    db.commit()
    db.refresh(photo)
    return UploadResult(id=photo.id, filename=photo.filename, path=photo.path, content_type=content_type)
