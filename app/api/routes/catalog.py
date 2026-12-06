"""Catálogo de serviços, mecânicos e boxes."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user, require_permission
from app.core.tenancy import require_company_record
from app.models.base import AuditLog
from app.models.catalog import Box, Mechanic, ServiceItem
from app.models.user import User
from app.schemas.catalog import (
    BoxCreate, BoxOut, BoxUpdate, MechanicCreate, MechanicOut, MechanicUpdate,
    ServiceItemCreate, ServiceItemOut, ServiceItemUpdate,
)

router = APIRouter(tags=["catalog"])


def _audit(db, user, entity, action, detail=None):
    db.add(AuditLog(user_id=user.id if user else None, entity=entity, action=action, detail=detail))


# --- Serviços do catálogo --------------------------------------------------

@router.get("/service-items", response_model=list[ServiceItemOut])
def list_services(
    category: str | None = None,
    db: Session = Depends(get_db),
    user: User = Depends(require_permission("catalog.view")),
):
    stmt = select(ServiceItem).where(ServiceItem.company_id == user.company_id)
    if category:
        stmt = stmt.where(ServiceItem.category == category)
    return db.execute(stmt.order_by(ServiceItem.category, ServiceItem.description)).scalars().all()


@router.post("/service-items", response_model=ServiceItemOut)
def create_service(payload: ServiceItemCreate, db: Session = Depends(get_db), user: User = Depends(require_permission("catalog.create"))):
    payload.company_id = user.company_id
    s = ServiceItem(**payload.model_dump())
    db.add(s)
    _audit(db, user, "service_item", "create", {"description": s.description})
    db.commit()
    db.refresh(s)
    return s


@router.put("/service-items/{item_id}", response_model=ServiceItemOut)
def update_service(item_id: int, payload: ServiceItemUpdate, db: Session = Depends(get_db), user: User = Depends(require_permission("catalog.update"))):
    s = db.get(ServiceItem, item_id)
    if not s or s.company_id != user.company_id:
        raise HTTPException(404, "Serviço não encontrado")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(s, k, v)
    db.commit()
    db.refresh(s)
    return s


# --- Mecânicos ------------------------------------------------------------

@router.get("/mechanics", response_model=list[MechanicOut])
def list_mechanics(db: Session = Depends(get_db), user: User = Depends(require_permission("mechanics.view"))):
    return db.execute(
        select(Mechanic).where(Mechanic.company_id == user.company_id, Mechanic.is_active == True)
    ).scalars().all()


@router.post("/mechanics", response_model=MechanicOut)
def create_mechanic(payload: MechanicCreate, db: Session = Depends(get_db), user: User = Depends(require_permission("mechanics.create"))):
    payload.company_id = user.company_id
    require_company_record(db, User, payload.user_id, user.company_id, "Usuário")
    m = Mechanic(**payload.model_dump())
    db.add(m)
    _audit(db, user, "mechanic", "create", {"name": m.name})
    db.commit()
    db.refresh(m)
    return m


@router.put("/mechanics/{m_id}", response_model=MechanicOut)
def update_mechanic(m_id: int, payload: MechanicUpdate, db: Session = Depends(get_db), user: User = Depends(require_permission("mechanics.update"))):
    m = db.get(Mechanic, m_id)
    if not m or m.company_id != user.company_id:
        raise HTTPException(404, "Mecânico não encontrado")
    updates = payload.model_dump(exclude_unset=True)
    if "user_id" in updates:
        require_company_record(db, User, updates["user_id"], user.company_id, "Usuário")
    for k, v in updates.items():
        setattr(m, k, v)
    db.commit()
    db.refresh(m)
    return m


# --- Boxes / elevadores ----------------------------------------------------

@router.get("/boxes", response_model=list[BoxOut])
def list_boxes(db: Session = Depends(get_db), user: User = Depends(require_permission("boxes.view"))):
    return db.execute(select(Box).where(Box.company_id == user.company_id)).scalars().all()


@router.post("/boxes", response_model=BoxOut)
def create_box(payload: BoxCreate, db: Session = Depends(get_db), user: User = Depends(require_permission("boxes.create"))):
    payload.company_id = user.company_id
    b = Box(**payload.model_dump())
    db.add(b)
    db.commit()
    db.refresh(b)
    return b


@router.put("/boxes/{box_id}", response_model=BoxOut)
def update_box(box_id: int, payload: BoxUpdate, db: Session = Depends(get_db), user: User = Depends(require_permission("boxes.update"))):
    b = db.get(Box, box_id)
    if not b or b.company_id != user.company_id:
        raise HTTPException(404, "Box não encontrado")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(b, k, v)
    db.commit()
    db.refresh(b)
    return b
