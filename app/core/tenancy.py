"""Helpers for enforcing company ownership on related records."""
from typing import TypeVar

from fastapi import HTTPException
from sqlalchemy.orm import Session

Record = TypeVar("Record")


def require_company_record(
    db: Session,
    model: type[Record],
    record_id: int | None,
    company_id: int,
    label: str,
) -> Record | None:
    if record_id is None:
        return None
    record = db.get(model, record_id)
    if record is None or getattr(record, "company_id", None) != company_id:
        raise HTTPException(404, f"{label} não encontrado")
    return record
