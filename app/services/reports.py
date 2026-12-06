"""Relatórios gerenciais e KPIs do dashboard."""
from datetime import date, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.base import PayableStatus, ReceivableStatus
from app.models.finance import CashMovement, CustomerReceivable, SupplierPayable
from app.models.quote import Quote
from app.models.workorder import WorkOrder, WorkOrderItem, WorkOrderStatus


def _today() -> date:
    return date.today()


def kpis(db: Session, company_id: int) -> dict:
    today = _today()
    start_month = today.replace(day=1)

    # Faturamento do mês (OS entregues)
    revenue = db.execute(
        select(func.coalesce(func.sum(WorkOrder.total), 0)).where(
            WorkOrder.company_id == company_id,
            WorkOrder.status.in_([WorkOrderStatus.concluded.value, WorkOrderStatus.delivered.value]),
            WorkOrder.delivered_at >= start_month,
        )
    ).scalar() or 0

    # Ticket médio
    os_count = db.execute(
        select(func.count(WorkOrder.id)).where(
            WorkOrder.company_id == company_id,
            WorkOrder.status.in_([WorkOrderStatus.concluded.value, WorkOrderStatus.delivered.value]),
            WorkOrder.delivered_at >= start_month,
        )
    ).scalar() or 0
    avg_ticket = (float(revenue) / os_count) if os_count else 0

    # Conversão de orçamento
    quotes_total = db.execute(
        select(func.count(Quote.id)).where(Quote.company_id == company_id)
    ).scalar() or 0
    quotes_approved = db.execute(
        select(func.count(Quote.id)).where(
            Quote.company_id == company_id, Quote.status == "aprovado"
        )
    ).scalar() or 0
    conversion = (quotes_approved / quotes_total * 100) if quotes_total else 0

    # Contas a receber (em aberto / atrasadas)
    receivables_open = db.execute(
        select(func.coalesce(func.sum(CustomerReceivable.amount - CustomerReceivable.paid_amount), 0)).where(
            CustomerReceivable.company_id == company_id,
            CustomerReceivable.status == ReceivableStatus.open.value,
        )
    ).scalar() or 0
    receivables_overdue = db.execute(
        select(func.coalesce(func.sum(CustomerReceivable.amount - CustomerReceivable.paid_amount), 0)).where(
            CustomerReceivable.company_id == company_id,
            CustomerReceivable.status == ReceivableStatus.overdue.value,
        )
    ).scalar() or 0

    # Contas a pagar atrasadas
    payables_overdue = db.execute(
        select(func.coalesce(func.sum(SupplierPayable.amount - SupplierPayable.paid_amount), 0)).where(
            SupplierPayable.company_id == company_id,
            SupplierPayable.status == PayableStatus.overdue.value,
        )
    ).scalar() or 0

    # OS abertas
    os_open = db.execute(
        select(func.count(WorkOrder.id)).where(
            WorkOrder.company_id == company_id,
            WorkOrder.status.in_([WorkOrderStatus.open.value, WorkOrderStatus.in_progress.value, WorkOrderStatus.waiting_parts.value]),
        )
    ).scalar() or 0

    # Saldo de caixa
    saldo = db.execute(
        select(func.coalesce(func.sum(CashMovement.amount), 0)).where(
            CashMovement.company_id == company_id, CashMovement.kind == "entrada"
        )
    ).scalar() or 0

    return {
        "faturamento_mes": float(revenue),
        "ticket_medio": round(float(avg_ticket), 2),
        "os_mes": os_count,
        "os_abertas": os_open,
        "conversao_orcamento_pct": round(float(conversion), 1),
        "orcamentos_total": quotes_total,
        "orcamentos_aprovados": quotes_approved,
        "receber_aberto": float(receivables_open),
        "receber_atrasado": float(receivables_overdue),
        "pagar_atrasado": float(payables_overdue),
        "saldo_caixa": float(saldo),
    }


def faturamento_periodo(db: Session, company_id: int, start: date, end: date) -> list[dict]:
    rows = db.execute(
        select(
            WorkOrder.delivered_at,
            WorkOrder.total,
            WorkOrder.number,
        ).where(
            WorkOrder.company_id == company_id,
            WorkOrder.status.in_([WorkOrderStatus.concluded.value, WorkOrderStatus.delivered.value]),
            WorkOrder.delivered_at >= start,
            WorkOrder.delivered_at <= end,
        )
    ).all()
    return [
        {"data": r[0], "numero": r[2], "valor": float(r[1] or 0)} for r in rows
    ]


def top_servicos(db: Session, company_id: int, limit: int = 10) -> list[dict]:
    rows = db.execute(
        select(
            WorkOrderItem.description,
            func.count(WorkOrderItem.id),
            func.coalesce(func.sum(WorkOrderItem.total), 0),
        ).select_from(WorkOrderItem).join(WorkOrder, WorkOrder.id == WorkOrderItem.work_order_id)
        .where(
            WorkOrder.company_id == company_id,
            WorkOrderItem.kind == "service",
        )
        .group_by(WorkOrderItem.description)
        .order_by(func.count(WorkOrderItem.id).desc())
        .limit(limit)
    ).all()
    return [{"descricao": r[0], "qtd": r[1], "total": float(r[2] or 0)} for r in rows]
