from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from enum import Enum
from typing import Callable, Iterable

from shop.cart import Cart
from shop.catalog import Catalog
from shop.customers import CustomerRegistry
from shop.errors import (
    EmptyCartError,
    InvalidOrderStateError,
    PaymentDeclinedError,
    UnknownOrderError,
)
from shop.events import EventBus
from shop.inventory import Inventory
from shop.pricing import PricingEngine, Quote


class OrderStatus(str, Enum):
    PAID = "paid"
    SHIPPED = "shipped"
    CANCELLED = "cancelled"
    REFUNDED = "refunded"


@dataclass
class OrderLine:
    sku: str
    name: str
    quantity: int
    unit_price: int
    gross: int
    discount: int

    @property
    def net(self) -> int:
        return self.gross - self.discount


@dataclass
class Order:
    id: str
    customer_id: str
    lines: list[OrderLine]
    subtotal: int
    discount: int
    tax: int
    total: int
    placed_on: str
    status: OrderStatus = OrderStatus.PAID
    payment_ref: str | None = None
    codes: list[str] = field(default_factory=list)

    def quantities(self) -> dict[str, int]:
        result: dict[str, int] = {}
        for line in self.lines:
            result[line.sku] = result.get(line.sku, 0) + line.quantity
        return result


@dataclass(frozen=True)
class Charge:
    payment_ref: str
    reference: str
    amount: int


@dataclass(frozen=True)
class Refund:
    payment_ref: str
    amount: int


class FakeGateway:
    def __init__(self, decline_over: int | None = None) -> None:
        self.decline_over = decline_over
        self.charges: list[Charge] = []
        self.refunds: list[Refund] = []

    def charge(self, amount: int, reference: str) -> str:
        if amount < 0:
            raise ValueError("amount must not be negative")
        if self.decline_over is not None and amount > self.decline_over:
            raise PaymentDeclinedError(f"{reference}: declined")
        payment_ref = f"PAY-{len(self.charges) + 1:04d}"
        self.charges.append(Charge(payment_ref, reference, amount))
        return payment_ref

    def refund(self, payment_ref: str, amount: int) -> None:
        charged = sum(c.amount for c in self.charges if c.payment_ref == payment_ref)
        refunded = sum(r.amount for r in self.refunds if r.payment_ref == payment_ref)
        if amount > charged - refunded:
            raise ValueError(f"{payment_ref}: refund exceeds charge")
        self.refunds.append(Refund(payment_ref, amount))


class Checkout:
    def __init__(
        self,
        catalog: Catalog,
        inventory: Inventory,
        customers: CustomerRegistry,
        engine: PricingEngine,
        gateway: FakeGateway | None = None,
        bus: EventBus | None = None,
        clock: Callable[[], date] = date.today,
    ) -> None:
        self.catalog = catalog
        self.inventory = inventory
        self.customers = customers
        self.engine = engine
        self.gateway = gateway or FakeGateway()
        self.bus = bus or EventBus()
        self.clock = clock
        self._orders: dict[str, Order] = {}
        self._next = 1

    def new_cart(self, customer_id: str) -> Cart:
        self.customers.get(customer_id)
        return Cart(customer_id, self.catalog)

    def quote(self, cart: Cart) -> Quote:
        customer = self.customers.get(cart.customer_id)
        return cart.totals(self.engine, customer.discount_bp)

    def _build_order(self, order_id: str, cart: Cart, quote: Quote) -> Order:
        lines = [
            OrderLine(q.sku, self.catalog.get(q.sku).name, q.quantity, q.unit_price, q.gross, q.discount)
            for q in quote.lines
        ]
        return Order(
            id=order_id,
            customer_id=cart.customer_id,
            lines=lines,
            subtotal=quote.subtotal,
            discount=quote.discount,
            tax=quote.tax,
            total=quote.total,
            placed_on=self.clock().isoformat(),
            codes=list(quote.codes),
        )

    def place_order(self, cart: Cart) -> Order:
        if cart.is_empty():
            raise EmptyCartError("cart is empty")
        quote = self.quote(cart)
        order_id = f"O{self._next:04d}"
        order = self._build_order(order_id, cart, quote)
        self.inventory.reserve_all(order.quantities(), order_id)
        try:
            order.payment_ref = self.gateway.charge(order.total, order_id)
        except PaymentDeclinedError:
            self.inventory.release_order(order_id)
            self.bus.publish("payment.declined", order_id=order_id, customer_id=cart.customer_id, total=order.total)
            raise
        self.inventory.commit_order(order_id)
        self._next += 1
        self._orders[order_id] = order
        cart.clear()
        self.bus.publish("order.placed", order_id=order_id, customer_id=order.customer_id, total=order.total)
        return order

    def add_order(self, order: Order) -> Order:
        if order.id in self._orders:
            raise ValueError(f"duplicate order {order.id}")
        self._orders[order.id] = order
        if order.id.startswith("O") and order.id[1:].isdigit():
            self._next = max(self._next, int(order.id[1:]) + 1)
        return order

    def get(self, order_id: str) -> Order:
        try:
            return self._orders[order_id]
        except KeyError:
            raise UnknownOrderError(order_id) from None

    def orders(self) -> list[Order]:
        return sorted(self._orders.values(), key=lambda o: o.id)

    def orders_for(self, customer_id: str) -> list[Order]:
        return [o for o in self.orders() if o.customer_id == customer_id]

    def _require(self, order: Order, *allowed: OrderStatus) -> None:
        if order.status not in allowed:
            raise InvalidOrderStateError(f"{order.id} is {order.status.value}")

    def ship(self, order_id: str) -> Order:
        order = self.get(order_id)
        self._require(order, OrderStatus.PAID)
        order.status = OrderStatus.SHIPPED
        self.bus.publish("order.shipped", order_id=order.id)
        return order

    def cancel(self, order_id: str) -> Order:
        order = self.get(order_id)
        self._require(order, OrderStatus.PAID)
        if order.payment_ref is not None:
            self.gateway.refund(order.payment_ref, order.total)
        self.inventory.restock(order.quantities())
        order.status = OrderStatus.CANCELLED
        self.bus.publish("order.cancelled", order_id=order.id, total=order.total)
        return order

    def refund(self, order_id: str) -> Order:
        order = self.get(order_id)
        self._require(order, OrderStatus.SHIPPED)
        if order.payment_ref is not None:
            self.gateway.refund(order.payment_ref, order.total)
        order.status = OrderStatus.REFUNDED
        self.bus.publish("order.refunded", order_id=order.id, total=order.total)
        return order


def revenue_orders(orders: Iterable[Order]) -> list[Order]:
    return [o for o in orders if o.status in (OrderStatus.PAID, OrderStatus.SHIPPED)]
