"""Controle de estoque."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user, require_permission
from app.core.tenancy import require_company_record
from app.models.base import AuditLog, MoveType
from app.models.finance import SupplierPayable, Supplier
from app.models.inventory import Product, StockMovement, StockReservation
from app.models.quote import Quote
from app.models.workorder import WorkOrder
from app.models.user import User
from app.schemas.common import Message
from app.schemas.inventory import ProductCreate, ProductOut, ProductUpdate, StockMoveIn, StockMovementOut, ReservationIn

router = APIRouter(prefix="/inventory", tags=["inventory"])


def _audit(db, user, entity, action, detail=None):
    db.add(AuditLog(user_id=user.id if user else None, entity=entity, action=action, detail=detail))


@router.get("/products", response_model=list[ProductOut])
def list_products(
    search: str | None = None,
    low_stock: bool = False,
    db: Session = Depends(get_db),
    user: User = Depends(require_permission("inventory.view")),
):
    stmt = select(Product).where(Product.company_id == user.company_id)
    if search:
        stmt = stmt.where(Product.description.ilike(f"%{search}%"))
    products = db.execute(stmt.order_by(Product.code)).scalars().all()
    if low_stock:
        products = [p for p in products if float(p.stock) <= float(p.stock_min)]
    return products


@router.get("/products/{p_id}", response_model=ProductOut)
def get_product(p_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    p = db.get(Product, p_id)
    if not p or p.company_id != user.company_id:
        raise HTTPException(404, "Produto não encontrado")
    return p


@router.post("/products", response_model=ProductOut)
def create_product(payload: ProductCreate, db: Session = Depends(get_db), user: User = Depends(require_permission("inventory.create"))):
    payload.company_id = user.company_id
    require_company_record(db, Supplier, payload.supplier_id, user.company_id, "Fornecedor")
    p = Product(**payload.model_dump())
    db.add(p)
    _audit(db, user, "product", "create", {"code": p.code})
    db.commit()
    db.refresh(p)
    return p


@router.put("/products/{p_id}", response_model=ProductOut)
def update_product(p_id: int, payload: ProductUpdate, db: Session = Depends(get_db), user: User = Depends(require_permission("inventory.update"))):
    p = db.get(Product, p_id)
    if not p or p.company_id != user.company_id:
        raise HTTPException(404, "Produto não encontrado")
    updates = payload.model_dump(exclude_unset=True)
    if "supplier_id" in updates:
        require_company_record(db, Supplier, updates["supplier_id"], user.company_id, "Fornecedor")
    for k, v in updates.items():
        setattr(p, k, v)
    db.commit()
    db.refresh(p)
    return p


@router.post("/movements", response_model=StockMovementOut)
def stock_movement(payload: StockMoveIn, db: Session = Depends(get_db), user: User = Depends(require_permission("inventory.move"))):
    p = db.get(Product, payload.product_id)
    if not p or p.company_id != user.company_id:
        raise HTTPException(404, "Produto não encontrado")
    qty = payload.quantity
    if qty < 0 and float(p.stock) + qty < 0:
        raise HTTPException(400, "Estoque insuficiente")
    require_company_record(db, WorkOrder, payload.work_order_id, user.company_id, "OS")
    require_company_record(db, Quote, payload.quote_id, user.company_id, "Orçamento")
    require_company_record(db, SupplierPayable, payload.supplier_payable_id, user.company_id, "Conta a pagar")
    p.stock = float(p.stock) + qty
    move = StockMovement(
        company_id=user.company_id, product_id=p.id,
        move_type=payload.move_type, quantity=qty, unit_cost=payload.unit_cost,
        work_order_id=payload.work_order_id, quote_id=payload.quote_id,
        supplier_payable_id=payload.supplier_payable_id, reference=payload.reference,
        notes=payload.notes, created_by=user.id,
    )
    _audit(db, user, "stock", "movement", {"product_id": p.id, "qty": qty})
    db.add(move)
    db.commit()
    db.refresh(move)
    return move


@router.get("/movements", response_model=list[StockMovementOut])
def list_movements(product_id: int | None = None, db: Session = Depends(get_db), user: User = Depends(require_permission("inventory.view"))):
    stmt = select(StockMovement).where(StockMovement.company_id == user.company_id)
    if product_id:
        stmt = stmt.where(StockMovement.product_id == product_id)
    return db.execute(stmt.order_by(StockMovement.created_at.desc())).scalars().all()


@router.post("/reservations", response_model=Message)
def create_reservation(payload: ReservationIn, db: Session = Depends(get_db), user: User = Depends(require_permission("inventory.reserve"))):
    p = db.get(Product, payload.product_id)
    if not p or p.company_id != user.company_id:
        raise HTTPException(404, "Produto não encontrado")
    entity_model = {"quote": Quote, "work_order": WorkOrder}.get(payload.entity)
    if entity_model is None:
        raise HTTPException(400, "Tipo de reserva inválido")
    require_company_record(db, entity_model, payload.entity_id, user.company_id, "Registro da reserva")
    available = float(p.stock) - sum(
        float(r.quantity) for r in db.execute(
            select(StockReservation).where(
                StockReservation.product_id == p.id,
                StockReservation.entity == payload.entity,
                StockReservation.entity_id == payload.entity_id,
                StockReservation.is_consumed == False,
            )
        ).scalars().all()
    )
    if available < payload.quantity:
        raise HTTPException(400, f"Estoque disponível insuficiente (disponível: {available:g})")
    r = StockReservation(
        company_id=user.company_id, product_id=p.id,
        entity=payload.entity, entity_id=payload.entity_id, quantity=payload.quantity,
    )
    db.add(r)
    db.commit()
    return Message(message="Reserva registrada")


@router.get("/reservations")
def list_reservations(db: Session = Depends(get_db), user: User = Depends(require_permission("inventory.view"))):
    return db.execute(
        select(StockReservation).where(StockReservation.company_id == user.company_id)
    ).scalars().all()
