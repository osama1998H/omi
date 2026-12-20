from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from shop.catalog import Catalog, Product
from shop.checkout import Order, OrderLine, OrderStatus
from shop.customers import Customer, CustomerRegistry, Tier
from shop.inventory import Inventory

SCHEMA_VERSION = 1


@dataclass
class ShopState:
    catalog: Catalog = field(default_factory=Catalog)
    customers: CustomerRegistry = field(default_factory=CustomerRegistry)
    inventory: Inventory = field(default_factory=Inventory)
    orders: list[Order] = field(default_factory=list)


def product_to_dict(product: Product) -> dict[str, Any]:
    return {
        "sku": product.sku,
        "name": product.name,
        "unit_price": product.unit_price,
        "category": product.category,
        "active": product.active,
        "tags": list(product.tags),
    }


def product_from_dict(data: dict[str, Any]) -> Product:
    return Product(
        sku=data["sku"],
        name=data["name"],
        unit_price=int(data["unit_price"]),
        category=data.get("category", "general"),
        active=bool(data.get("active", True)),
        tags=tuple(data.get("tags", ())),
    )


def customer_to_dict(customer: Customer) -> dict[str, Any]:
    return {"id": customer.id, "name": customer.name, "email": customer.email, "tier": customer.tier.value}


def customer_from_dict(data: dict[str, Any]) -> Customer:
    return Customer(id=data["id"], name=data["name"], email=data["email"], tier=Tier(data.get("tier", "standard")))


def line_to_dict(line: OrderLine) -> dict[str, Any]:
    return {
        "sku": line.sku,
        "name": line.name,
        "quantity": line.quantity,
        "unit_price": line.unit_price,
        "gross": line.gross,
        "discount": line.discount,
    }


def line_from_dict(data: dict[str, Any]) -> OrderLine:
    return OrderLine(
        sku=data["sku"],
        name=data["name"],
        quantity=int(data["quantity"]),
        unit_price=int(data["unit_price"]),
        gross=int(data["gross"]),
        discount=int(data.get("discount", 0)),
    )


def order_to_dict(order: Order) -> dict[str, Any]:
    return {
        "id": order.id,
        "customer_id": order.customer_id,
        "lines": [line_to_dict(line) for line in order.lines],
        "subtotal": order.subtotal,
        "discount": order.discount,
        "tax": order.tax,
        "total": order.total,
        "placed_on": order.placed_on,
        "status": order.status.value,
        "payment_ref": order.payment_ref,
        "codes": list(order.codes),
    }


def order_from_dict(data: dict[str, Any]) -> Order:
    return Order(
        id=data["id"],
        customer_id=data["customer_id"],
        lines=[line_from_dict(line) for line in data.get("lines", [])],
        subtotal=int(data["subtotal"]),
        discount=int(data.get("discount", 0)),
        tax=int(data.get("tax", 0)),
        total=int(data["total"]),
        placed_on=data["placed_on"],
        status=OrderStatus(data.get("status", "paid")),
        payment_ref=data.get("payment_ref"),
        codes=list(data.get("codes", [])),
    )


def state_to_dict(state: ShopState) -> dict[str, Any]:
    return {
        "version": SCHEMA_VERSION,
        "products": [product_to_dict(p) for p in state.catalog.products(include_inactive=True)],
        "customers": [customer_to_dict(c) for c in state.customers.all()],
        "inventory": state.inventory.levels(),
        "orders": [order_to_dict(o) for o in sorted(state.orders, key=lambda o: o.id)],
    }


def state_from_dict(data: dict[str, Any]) -> ShopState:
    version = data.get("version", 1)
    if not isinstance(version, int) or version > SCHEMA_VERSION:
        raise ValueError(f"unsupported state version {version!r}")
    return ShopState(
        catalog=Catalog(product_from_dict(p) for p in data.get("products", [])),
        customers=CustomerRegistry(customer_from_dict(c) for c in data.get("customers", [])),
        inventory=Inventory({sku: int(qty) for sku, qty in data.get("inventory", {}).items()}),
        orders=[order_from_dict(o) for o in data.get("orders", [])],
    )


def save_state(state: ShopState, path: str | os.PathLike[str]) -> None:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = target.with_name(target.name + ".tmp")
    temporary.write_text(json.dumps(state_to_dict(state), indent=2, sort_keys=True) + "\n")
    os.replace(temporary, target)


def load_state(path: str | os.PathLike[str]) -> ShopState:
    source = Path(path)
    if not source.exists():
        return ShopState()
    return state_from_dict(json.loads(source.read_text()))
