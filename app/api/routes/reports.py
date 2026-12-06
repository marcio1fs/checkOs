"""Dashboard e relatórios."""
from datetime import date

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user, require_permission
from app.models.base import AuditLog
from app.models.user import User
from app.services import reports

router = APIRouter(prefix="/reports", tags=["reports"])


@router.get("/kpis")
def dashboard_kpis(db: Session = Depends(get_db), user: User = Depends(require_permission("dashboard.view"))):
    return reports.kpis(db, user.company_id)


@router.get("/faturamento")
def faturamento(
    start: date | None = None,
    end: date | None = None,
    db: Session = Depends(get_db),
    user: User = Depends(require_permission("reports.view")),
):
    start = start or date.today().replace(day=1)
    end = end or date.today()
    return reports.faturamento_periodo(db, user.company_id, start, end)


@router.get("/top-servicos")
def top_servicos(
    limit: int = 10,
    db: Session = Depends(get_db),
    user: User = Depends(require_permission("reports.view")),
):
    return reports.top_servicos(db, user.company_id, limit)


@router.get("/audit")
def audit_log(db: Session = Depends(get_db), user: User = Depends(require_permission("users.view"))):
    return db.query(AuditLog).filter(AuditLog.company_id == user.company_id).order_by(
        AuditLog.created_at.desc()
    ).limit(200).all()
