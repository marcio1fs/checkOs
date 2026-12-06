"""Geração de PDFs (orçamento e Ordem de Serviço) via ReportLab."""
from datetime import datetime
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.platypus import (
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)
from reportlab.lib.styles import getSampleStyleSheet

from app.core.config import settings


def _money(v) -> str:
    try:
        return f"R$ {float(v):,.2f}".replace(".", "X").replace(",", ".").replace("X", ",")
    except (TypeError, ValueError):
        return "R$ 0,00"


def _build_doc(filename: str, title: str, rows_data: list) -> str:
    path = Path(settings.pdf_dir) / filename
    doc = SimpleDocTemplate(str(path), pagesize=A4, topMargin=18 * mm, bottomMargin=18 * mm)
    styles = getSampleStyleSheet()
    story = [
        Paragraph(f"<b>{title}</b>", styles["Title"]),
        Spacer(1, 6 * mm),
    ]
    for line in rows_data:
        if isinstance(line, str):
            story.append(Paragraph(line, styles["Normal"]))
            story.append(Spacer(1, 2 * mm))
        else:
            # table
            t = Table(line, colWidths=[120 * mm, 40 * mm])
            t.setStyle(TableStyle([
                ("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#eef2f7")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ]))
            story.append(t)
            story.append(Spacer(1, 4 * mm))
    doc.build(story)
    return str(path)


def quote_pdf(quote, company) -> str:
    data = [
        [["Cliente", quote.client_name], ["Data", datetime.now().strftime("%d/%m/%Y %H:%M")]],
        ["<b>Orçamento</b>  nº " + str(quote.number)],
        ["<b>Cliente:</b> " + (quote.client_name or "")],
        [["Veículo", quote.vehicle_label or "-"], ["Status", quote.status],
         ["Validade", str(quote.valid_until or "-")]],
        ["<b>Itens</b>"],
    ]
    table_rows = [["Item", "Qtd", "Preço unit.", "Total"]]
    for it in quote.items:
        table_rows.append([it.description, f"{it.quantity:g}", _money(it.unit_price), _money(it.total)])
    table_rows.append(["", "", "<b>Total</b>", f"<b>{_money(quote.total)}</b>"])
    data.append(table_rows)
    if quote.observations:
        data.append(["<b>Observações:</b> " + quote.observations])
    if company:
        data.append(["<b>Empresa:</b> " + company.name])
    return _build_doc(f"quote_{quote.number}.pdf", "Orçamento", data)


def work_order_pdf(os_obj, company) -> str:
    data = [
        [["Nº OS", os_obj.number], ["Data", datetime.now().strftime("%d/%m/%Y %H:%M")]],
        ["<b>ORDEM DE SERVIÇO</b>"],
        ["<b>Cliente:</b> " + (os_obj.client_name or "") + f"  ({os_obj.client_document or ''})"],
        ["<b>Veículo:</b> " + (os_obj.vehicle_label or "-") + (f"  -  Placa {os_obj.vehicle_plate}" if os_obj.vehicle_plate else "")],
        ["<b>Km:</b> " + (f"{os_obj.vehicle_odometer:g}" if os_obj.vehicle_odometer is not None else "-")],
        ["<b>Status:</b> " + os_obj.status],
        ["<b>Itens</b>"],
    ]
    table_rows = [["Item", "Qtd", "Preço unit.", "Total"]]
    for it in os_obj.items:
        table_rows.append([it.description, f"{it.quantity:g}", _money(it.unit_price), _money(it.total)])
    table_rows.append(["", "", "<b>Total</b>", f"<b>{_money(os_obj.total)}</b>"])
    data.append(table_rows)
    if os_obj.observations:
        data.append(["<b>Observações:</b> " + os_obj.observations])
    if company:
        data.append(["<b>Empresa:</b> " + company.name])
    return _build_doc(f"os_{os_obj.number}.pdf", "Ordem de Serviço", data)
