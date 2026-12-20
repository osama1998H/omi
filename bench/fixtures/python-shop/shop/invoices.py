from __future__ import annotations

import json
from typing import Any

from shop.checkout import Order
from shop.customers import Customer
from shop.money import format_cents

COLUMNS = (("SKU", 10), ("Item", 24), ("Qty", 5), ("Unit", 10), ("Amount", 10))


def invoice_number(order: Order) -> str:
    return f"INV-{order.id}"


def _row(values: tuple[str, ...]) -> str:
    cells = []
    for (_, width), value in zip(COLUMNS, values):
        if value and (value[0].isdigit() or value[0] == "-"):
            cells.append(value.rjust(width))
        else:
            cells.append(value[:width].ljust(width))
    return " ".join(cells).rstrip()


def _total_row(label: str, amount: str) -> str:
    return f"{label}: {amount}"


def invoice_lines(order: Order, customer: Customer) -> list[str]:
    lines = [
        f"INVOICE {invoice_number(order)}",
        f"Order: {order.id}",
        f"Date: {order.placed_on}",
        f"Bill to: {customer.name} <{customer.email}>",
        f"Status: {order.status.value}",
        "",
        _row(tuple(name for name, _ in COLUMNS)),
    ]
    for line in order.lines:
        lines.append(_row((line.sku, line.name, str(line.quantity), format_cents(line.unit_price), format_cents(line.net))))
    lines.append("")
    lines.append(_total_row("Subtotal", format_cents(order.subtotal)))
    if order.discount:
        lines.append(_total_row("Discount", format_cents(-order.discount)))
    lines.append(_total_row("Tax", format_cents(order.tax)))
    lines.append(_total_row("Total", format_cents(order.total)))
    if order.codes:
        lines.append(f"Codes: {', '.join(order.codes)}")
    return lines


def render_text(order: Order, customer: Customer) -> str:
    return "\n".join(invoice_lines(order, customer)) + "\n"


def invoice_dict(order: Order, customer: Customer) -> dict[str, Any]:
    return {
        "invoice": invoice_number(order),
        "order_id": order.id,
        "date": order.placed_on,
        "status": order.status.value,
        "customer": {"id": customer.id, "name": customer.name, "email": customer.email},
        "lines": [
            {
                "sku": line.sku,
                "name": line.name,
                "quantity": line.quantity,
                "unit_price": line.unit_price,
                "discount": line.discount,
                "amount": line.net,
            }
            for line in order.lines
        ],
        "subtotal": order.subtotal,
        "discount": order.discount,
        "tax": order.tax,
        "total": order.total,
        "codes": list(order.codes),
    }


def render_json(order: Order, customer: Customer) -> str:
    return json.dumps(invoice_dict(order, customer), indent=2, sort_keys=True)
