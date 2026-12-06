"""Módulo financeiro."""
from datetime import date, datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user, require_permission
from app.core.tenancy import require_company_record
from app.models.base import PayableStatus, PaymentMethod, ReceivableStatus
from app.models.client import Client
from app.models.finance import (
    BankAccount,
    CashMovement,
    CustomerReceivable,
    Payment,
    Supplier,
    SupplierPayable,
)
from app.models.user import User
from app.models.quote import Quote
from app.models.workorder import WorkOrder
from app.schemas.common import Message
from app.schemas.finance import (
    BankAccountCreate,
    BankAccountOut,
    CashMovementIn,
    CustomerReceivableCreate,
    CustomerReceivableOut,
    PaymentIn,
    PaymentOut,
    SupplierCreate,
    SupplierOut,
    SupplierPayableCreate,
    SupplierPayableOut,
)

router = APIRouter(prefix="/finance", tags=["finance"])


def _audit(db, user, entity, action, detail=None):
    from app.models.base import AuditLog
    db.add(AuditLog(user_id=user.id if user else None, entity=entity, action=action, detail=detail))


# --- Fornecedores ----------------------------------------------------------

@router.get("/suppliers", response_model=list[SupplierOut])
def list_suppliers(db: Session = Depends(get_db), user: User = Depends(require_permission("finance.view"))):
    return db.execute(select(Supplier).where(Supplier.company_id == user.company_id)).scalars().all()


@router.post("/suppliers", response_model=SupplierOut)
def create_supplier(payload: SupplierCreate, db: Session = Depends(get_db), user: User = Depends(require_permission("finance.create"))):
    payload.company_id = user.company_id
    s = Supplier(**payload.model_dump())
    db.add(s)
    db.commit()
    db.refresh(s)
    return s


# --- Conta a receber -------------------------------------------------------

@router.get("/receivables", response_model=list[CustomerReceivableOut])
def list_receivables(db: Session = Depends(get_db), user: User = Depends(require_permission("finance.view"))):
    return db.execute(
        select(CustomerReceivable).where(CustomerReceivable.company_id == user.company_id)
    ).scalars().all()


@router.post("/receivables", response_model=CustomerReceivableOut)
def create_receivable(payload: CustomerReceivableCreate, db: Session = Depends(get_db), user: User = Depends(require_permission("finance.create"))):
    payload.company_id = user.company_id
    require_company_record(db, Client, payload.client_id, user.company_id, "Cliente")
    work_order = require_company_record(db, WorkOrder, payload.work_order_id, user.company_id, "OS")
    quote = require_company_record(db, Quote, payload.quote_id, user.company_id, "Orçamento")
    if work_order and work_order.client_id != payload.client_id:
        raise HTTPException(400, "A OS não pertence ao cliente informado")
    if quote and quote.client_id != payload.client_id:
        raise HTTPException(400, "O orçamento não pertence ao cliente informado")
    r = CustomerReceivable(**payload.model_dump())
    db.add(r)
    db.commit()
    db.refresh(r)
    return r


@router.post("/receivables/{r_id}/pay", response_model=Message)
def pay_receivable(r_id: int, payload: PaymentIn, db: Session = Depends(get_db), user: User = Depends(require_permission("finance.pay"))):
    r = db.get(CustomerReceivable, r_id)
    if not r or r.company_id != user.company_id:
        raise HTTPException(404, "Conta não encontrada")
    payload.kind = "receivable"
    payload.entity_id = r_id
    _apply_payment(db, r, payload, user)
    return Message(message="Pagamento registrado")


# --- Conta a pagar ---------------------------------------------------------

@router.get("/payables", response_model=list[SupplierPayableOut])
def list_payables(db: Session = Depends(get_db), user: User = Depends(require_permission("finance.view"))):
    return db.execute(
        select(SupplierPayable).where(SupplierPayable.company_id == user.company_id)
    ).scalars().all()


@router.post("/payables", response_model=SupplierPayableOut)
def create_payable(payload: SupplierPayableCreate, db: Session = Depends(get_db), user: User = Depends(require_permission("finance.create"))):
    payload.company_id = user.company_id
    require_company_record(db, Supplier, payload.supplier_id, user.company_id, "Fornecedor")
    p = SupplierPayable(**payload.model_dump())
    db.add(p)
    db.commit()
    db.refresh(p)
    return p


@router.post("/payables/{p_id}/pay", response_model=Message)
def pay_payable(p_id: int, payload: PaymentIn, db: Session = Depends(get_db), user: User = Depends(require_permission("finance.pay"))):
    p = db.get(SupplierPayable, p_id)
    if not p or p.company_id != user.company_id:
        raise HTTPException(404, "Conta não encontrada")
    payload.kind = "payable"
    payload.entity_id = p_id
    _apply_payment(db, p, payload, user)
    return Message(message="Pagamento registrado")


def _apply_payment(db: Session, entity, payload: PaymentIn, user: User) -> None:
    require_company_record(db, BankAccount, payload.account_id, user.company_id, "Conta bancária")
    pay = Payment(
        company_id=user.company_id, kind=payload.kind, entity_id=entity.id,
        amount=payload.amount, method=payload.method, account_id=payload.account_id,
        received_at=payload.received_at or datetime.now(timezone.utc), notes=payload.notes,
    )
    db.add(pay)
    entity.paid_amount = float(entity.paid_amount or 0) + payload.amount
    remaining = float(entity.amount) - float(entity.paid_amount)
    if remaining <= 0.01:
        entity.status = ReceivableStatus.paid.value if payload.kind == "receivable" else PayableStatus.paid.value
    elif payload.kind == "receivable":
        entity.status = ReceivableStatus.open.value
    # registra movimento de caixa
    cm = CashMovement(
        company_id=user.company_id, account_id=payload.account_id,
        kind="entrada" if payload.kind == "receivable" else "saída",
        description=f"{'Recebimento' if payload.kind == 'receivable' else 'Pagamento'} - {payload.method}",
        amount=payload.amount, date=date.today(), payment_id=pay.id,
    )
    db.add(cm)
    _audit(db, user, "payment", "create", {"entity_id": entity.id, "amount": payload.amount})
    db.commit()


# --- Bancos / caixa --------------------------------------------------------

@router.get("/accounts", response_model=list[BankAccountOut])
def list_accounts(db: Session = Depends(get_db), user: User = Depends(require_permission("finance.view"))):
    return db.execute(select(BankAccount).where(BankAccount.company_id == user.company_id)).scalars().all()


@router.post("/accounts", response_model=BankAccountOut)
def create_account(payload: BankAccountCreate, db: Session = Depends(get_db), user: User = Depends(require_permission("finance.create"))):
    payload.company_id = user.company_id
    payload.current_balance = payload.initial_balance
    a = BankAccount(**payload.model_dump())
    db.add(a)
    db.commit()
    db.refresh(a)
    return a


@router.post("/cash-movements", response_model=Message)
def cash_movement(payload: CashMovementIn, db: Session = Depends(get_db), user: User = Depends(require_permission("finance.create"))):
    require_company_record(db, BankAccount, payload.account_id, user.company_id, "Conta bancária")
    cm = CashMovement(
        company_id=user.company_id, account_id=payload.account_id,
        kind=payload.kind, description=payload.description,
        amount=payload.amount, date=payload.date or date.today(),
    )
    db.add(cm)
    db.commit()
    return Message(message="Movimento registrado")


@router.get("/cash-movements")
def list_cash_movements(db: Session = Depends(get_db), user: User = Depends(require_permission("finance.view"))):
    return db.execute(
        select(CashMovement).where(CashMovement.company_id == user.company_id)
        .order_by(CashMovement.date.desc())
    ).scalars().all()
