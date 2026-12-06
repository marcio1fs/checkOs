"""Popula o banco com dados de exemplo para demonstração do CheckOS.

Uso: python scripts/seed_demo.py
Cria cliente, veículo, catálogo, mecânico, box, orçamento aprovado,
OS derivada, movimentação de estoque, conta a receber e agendamento.
"""
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.core.database import SessionLocal, init_db
from app.models.base import Company, QuoteStatus
from app.models.catalog import Box, Mechanic, ServiceItem
from app.models.client import Client, Vehicle
from app.models.finance import CustomerReceivable
from app.models.inventory import Product
from app.models.quote import Quote, QuoteItem
from app.models.user import User
from app.models.workorder import WorkOrder, WorkOrderItem
from app.core.security import hash_password
from app.services.numbering import next_number


def main() -> None:
    init_db()
    db = SessionLocal()
    try:
        company = db.query(Company).first()
        if company is None:
            company = Company(name="Oficina do Zé")
            db.add(company)
            db.commit()
            db.refresh(company)

        admin = db.query(User).first()
        if admin is None:
            admin = User(company_id=company.id, name="Administrador", username="admin",
                         password_hash=hash_password("admin123"), role="administrador")
            db.add(admin)
            db.commit()
            db.refresh(admin)

        if db.query(Client).first() is not None:
            print("Banco já contém dados de exemplo. Pulo.")
            return

        # Cliente + veículo
        cliente = Client(company_id=company.id, kind="PF", name="João da Silva",
                         document="123.456.789-00", phone="73 9999-1111",
                         whatsapp="73 9999-1111", classification="particular",
                         city="Itapetinga", state="BA")
        db.add(cliente)
        db.commit()
        db.refresh(cliente)

        carro = Vehicle(company_id=company.id, client_id=cliente.id, plate="ABC1D23",
                        brand="Fiat", model="Uno", year_model="2019", odometer=85000,
                        fuel="Gasolina", vehicle_type="carro", next_revision_date=date(2026, 12, 20))
        db.add(carro)
        db.commit()
        db.refresh(carro)

        # Catálogo
        for desc, min, price, cat in [
            ("Revisão de 10000 km", 120, 150, "motor"),
            ("Troca de óleo", 45, 80, "motor"),
            ("Revisão de freio", 90, 120, "freio"),
            ("Alinhamento e balanceamento", 60, 100, "suspensão"),
        ]:
            db.add(ServiceItem(company_id=company.id, description=desc, estimated_minutes=min,
                               labor_price=price, category=cat))
        db.commit()

        mecanico = Mechanic(company_id=company.id, name="Pedro Mecânico", phone="73 9888-2222",
                            specialties=["motor", "freio"], commission_mode="percent_labor",
                            commission_percent=10, hourly_rate=40)
        db.add(mecanico)
        box = Box(company_id=company.id, name="Box 1", kind="box", capacity=1)
        db.add(box)
        db.commit()
        db.refresh(mecanico)
        db.refresh(box)

        # Estoque
        oleo = Product(company_id=company.id, code="OL-001", description="Óleo motor 4L",
                       unit="un", stock=25, stock_min=5, sale_price=45, cost_price=30)
        db.add(oleo)
        db.commit()
        db.refresh(oleo)

        # Orçamento aprovado -> OS
        quote = Quote(company_id=company.id, number=next_number(db, "quote", date.today().year),
                      client_id=cliente.id, vehicle_id=carro.id,
                      client_name=cliente.name,
                      vehicle_label=f"{carro.brand} {carro.model} {carro.year_model}",
                      status=QuoteStatus.approved.value, valid_until=date(2026, 12, 31),
                      created_by=admin.id)
        db.add(quote)
        db.commit()
        db.refresh(quote)
        db.add_all([
            QuoteItem(quote_id=quote.id, kind="service", description="Troca de óleo",
                      quantity=1, unit_price=80, total=80),
            QuoteItem(quote_id=quote.id, kind="part", description="Óleo motor 4L",
                      quantity=1, unit_price=45, total=45),
        ])
        db.commit()
        quote.labor_total, quote.parts_total, quote.total = 80, 45, 125
        db.commit()

        os_obj = WorkOrder(company_id=company.id, number=next_number(db, "work_order", date.today().year),
                           client_id=cliente.id, vehicle_id=carro.id,
                           client_name=cliente.name, client_document=cliente.document,
                           client_phone=cliente.phone,
                           vehicle_label=f"{carro.brand} {carro.model} {carro.year_model}",
                           vehicle_plate=carro.plate, vehicle_odometer=carro.odometer,
                           quote_id=quote.id, created_by=admin.id)
        db.add(os_obj)
        db.commit()
        db.refresh(os_obj)
        quote.work_order_id = os_obj.id
        db.add_all([
            WorkOrderItem(work_order_id=os_obj.id, kind="service", description="Troca de óleo",
                          quantity=1, unit_price=80, total=80),
            WorkOrderItem(work_order_id=os_obj.id, kind="part", description="Óleo motor 4L",
                          quantity=1, unit_price=45, total=45),
        ])
        os_obj.labor_total, os_obj.parts_total, os_obj.total = 80, 45, 125
        db.commit()

        # Recebível
        db.add(CustomerReceivable(company_id=company.id, client_id=cliente.id,
                                  work_order_id=os_obj.id, description="Faturamento de OS",
                                  amount=125, due_date=date(2026, 12, 20)))
        db.commit()

        print("Dados de exemplo criados:")
        print("  Cliente:", cliente.name)
        print("  Veículo:", carro.plate, carro.brand, carro.model)
        print("  Orçamento:", quote.number, "(aprovado)")
        print("  OS:", os_obj.number)
        print("  Login: admin / admin123")
    finally:
        db.close()


if __name__ == "__main__":
    main()
