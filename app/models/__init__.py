"""Modelos SQLAlchemy do CheckOS.

Organização em arquivos por módulo. Todos importam ``app.core.database.Base``.
"""
from app.models.base import (
    Company,
    CompanyMembership,
    AuditLog,
    Attachment,
    Notification,
    EnumMixin,
    MoneyMixin,
)
from app.models.user import User, RoleEnum
from app.models.client import Client, Vehicle, VehiclePhoto
from app.models.catalog import ServiceItem, Mechanic, Box
from app.models.quote import Quote, QuoteItem
from app.models.appointment import Appointment
from app.models.workorder import WorkOrder, WorkOrderItem, LaborEntry, WorkOrderStatus
from app.models.inventory import Product, StockMovement, StockReservation
from app.models.finance import (
    CustomerReceivable,
    Supplier,
    SupplierPayable,
    Payment,
    BankAccount,
    CashMovement,
)

__all__ = [
    "Company",
    "CompanyMembership",
    "AuditLog",
    "Attachment",
    "Notification",
    "EnumMixin",
    "MoneyMixin",
    "User",
    "RoleEnum",
    "Client",
    "Vehicle",
    "VehiclePhoto",
    "ServiceItem",
    "Mechanic",
    "Box",
    "Quote",
    "QuoteItem",
    "Appointment",
    "WorkOrder",
    "WorkOrderItem",
    "LaborEntry",
    "WorkOrderStatus",
    "Product",
    "StockMovement",
    "StockReservation",
    "CustomerReceivable",
    "Supplier",
    "SupplierPayable",
    "Payment",
    "BankAccount",
    "CashMovement",
]
