from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

from shop.checkout import Order, revenue_orders
from shop.money import format_cents, round_half_even


@dataclass(frozen=True)
class Summary:
    order_count: int
    gross: int
    discount: int
    tax: int
    revenue: int

    @property
    def average_order(self) -> int:
        if self.order_count == 0:
            return 0
        return round_half_even(self.revenue, self.order_count)


def summary(orders: Iterable[Order]) -> Summary:
    counted = revenue_orders(orders)
    return Summary(
        order_count=len(counted),
        gross=sum(o.subtotal for o in counted),
        discount=sum(o.discount for o in counted),
        tax=sum(o.tax for o in counted),
        revenue=sum(o.total for o in counted),
    )


def _add(bucket: dict[str, int], key: str, amount: int) -> None:
    bucket[key] = bucket.get(key, 0) + amount


def revenue_by_day(orders: Iterable[Order]) -> dict[str, int]:
    result: dict[str, int] = {}
    for order in revenue_orders(orders):
        _add(result, order.placed_on, order.total)
    return dict(sorted(result.items()))


def revenue_by_customer(orders: Iterable[Order]) -> dict[str, int]:
    result: dict[str, int] = {}
    for order in revenue_orders(orders):
        _add(result, order.customer_id, order.total)
    return dict(sorted(result.items()))


def revenue_by_sku(orders: Iterable[Order]) -> dict[str, int]:
    result: dict[str, int] = {}
    for order in revenue_orders(orders):
        for line in order.lines:
            _add(result, line.sku, line.net)
    return dict(sorted(result.items()))


def units_by_sku(orders: Iterable[Order]) -> dict[str, int]:
    result: dict[str, int] = {}
    for order in revenue_orders(orders):
        for line in order.lines:
            _add(result, line.sku, line.quantity)
    return dict(sorted(result.items()))


def top_products(orders: Iterable[Order], n: int = 5) -> list[tuple[str, int]]:
    ranked = sorted(revenue_by_sku(orders).items(), key=lambda item: (-item[1], item[0]))
    return ranked[:n]


def status_counts(orders: Iterable[Order]) -> dict[str, int]:
    result: dict[str, int] = {}
    for order in orders:
        _add(result, order.status.value, 1)
    return dict(sorted(result.items()))


def render_summary(orders: Iterable[Order]) -> str:
    materialized = list(orders)
    report = summary(materialized)
    lines = [
        f"Orders: {report.order_count}",
        f"Gross: {format_cents(report.gross)}",
        f"Discounts: {format_cents(report.discount)}",
        f"Tax: {format_cents(report.tax)}",
        f"Revenue: {format_cents(report.revenue)}",
        f"Average order: {format_cents(report.average_order)}",
    ]
    top = top_products(materialized, 3)
    if top:
        lines.append("Top products:")
        lines.extend(f"  {sku}: {format_cents(amount)}" for sku, amount in top)
    return "\n".join(lines) + "\n"
