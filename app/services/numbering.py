"""Geração de números sequenciais por entidade (ex: OS, orçamento)."""
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.quote import Quote
from app.models.workorder import WorkOrder

PREFIXES = {
    "quote": "OR",
    "work_order": "OS",
}


def next_number(db: Session, kind: str, year: int) -> str:
    """Gera um número no formato PREFIXO-AAAA-NNNN (sequência anual por empresa)."""
    prefix = PREFIXES[kind]
    if kind == "quote":
        stmt = select(func.count()).select_from(Quote).where(
            Quote.number.like(f"{prefix}-{year}-%")
        )
    else:
        stmt = select(func.count()).select_from(WorkOrder).where(
            WorkOrder.number.like(f"{prefix}-{year}-%")
        )
    count = db.execute(stmt).scalar() or 0
    return f"{prefix}-{year}-{count + 1:04d}"
