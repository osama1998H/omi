from __future__ import annotations

import argparse
import sys
from typing import Sequence, TextIO

from shop.catalog import Product
from shop.customers import Tier
from shop.errors import ShopError
from shop.invoices import render_json, render_text
from shop.money import format_cents, parse_cents
from shop.reports import render_summary
from shop.storage import ShopState, load_state, save_state


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="shop")
    parser.add_argument("--state", default="shop.json")
    commands = parser.add_subparsers(dest="command", required=True)

    products = commands.add_parser("products")
    products.add_argument("--category")
    products.add_argument("--all", action="store_true")

    add_product = commands.add_parser("add-product")
    add_product.add_argument("sku")
    add_product.add_argument("name")
    add_product.add_argument("price")
    add_product.add_argument("--category", default="general")

    set_price = commands.add_parser("set-price")
    set_price.add_argument("sku")
    set_price.add_argument("price")

    receive = commands.add_parser("receive")
    receive.add_argument("sku")
    receive.add_argument("quantity", type=int)

    commands.add_parser("stock")
    commands.add_parser("customers")

    add_customer = commands.add_parser("add-customer")
    add_customer.add_argument("name")
    add_customer.add_argument("email")
    add_customer.add_argument("--tier", default="standard", choices=[t.value for t in Tier])

    commands.add_parser("report")

    invoice = commands.add_parser("invoice")
    invoice.add_argument("order_id")
    invoice.add_argument("--json", action="store_true")
    return parser


def _products(state: ShopState, args: argparse.Namespace, out: TextIO) -> bool:
    chosen = state.catalog.products(include_inactive=args.all)
    if args.category:
        chosen = [p for p in chosen if p.category == args.category]
    for product in chosen:
        flag = "" if product.active else " (inactive)"
        out.write(f"{product.sku}\t{product.name}\t{format_cents(product.unit_price)}\t{product.category}{flag}\n")
    return False


def _add_product(state: ShopState, args: argparse.Namespace, out: TextIO) -> bool:
    product = Product(args.sku, args.name, parse_cents(args.price), args.category)
    state.catalog.add(product)
    out.write(f"added {product.sku}\n")
    return True


def _set_price(state: ShopState, args: argparse.Namespace, out: TextIO) -> bool:
    product = state.catalog.update_price(args.sku, parse_cents(args.price))
    out.write(f"{product.sku} now {format_cents(product.unit_price)}\n")
    return True


def _receive(state: ShopState, args: argparse.Namespace, out: TextIO) -> bool:
    state.catalog.get(args.sku)
    level = state.inventory.receive(args.sku, args.quantity)
    out.write(f"{args.sku} on hand {level}\n")
    return True


def _stock(state: ShopState, args: argparse.Namespace, out: TextIO) -> bool:
    for sku, level in state.inventory.levels().items():
        out.write(f"{sku}\t{level}\n")
    return False


def _customers(state: ShopState, args: argparse.Namespace, out: TextIO) -> bool:
    for customer in state.customers.all():
        out.write(f"{customer.id}\t{customer.name}\t{customer.email}\t{customer.tier.value}\n")
    return False


def _add_customer(state: ShopState, args: argparse.Namespace, out: TextIO) -> bool:
    customer = state.customers.register(args.name, args.email, Tier(args.tier))
    out.write(f"added {customer.id}\n")
    return True


def _report(state: ShopState, args: argparse.Namespace, out: TextIO) -> bool:
    out.write(render_summary(state.orders))
    return False


def _invoice(state: ShopState, args: argparse.Namespace, out: TextIO) -> bool:
    matches = [o for o in state.orders if o.id == args.order_id]
    if not matches:
        raise ShopError(f"unknown order {args.order_id}")
    order = matches[0]
    customer = state.customers.get(order.customer_id)
    out.write(render_json(order, customer) + "\n" if args.json else render_text(order, customer))
    return False


HANDLERS = {
    "products": _products,
    "add-product": _add_product,
    "set-price": _set_price,
    "receive": _receive,
    "stock": _stock,
    "customers": _customers,
    "add-customer": _add_customer,
    "report": _report,
    "invoice": _invoice,
}


def main(argv: Sequence[str] | None = None, out: TextIO | None = None, err: TextIO | None = None) -> int:
    out = out or sys.stdout
    err = err or sys.stderr
    args = build_parser().parse_args(argv)
    state = load_state(args.state)
    try:
        changed = HANDLERS[args.command](state, args, out)
    except (ShopError, ValueError, KeyError) as error:
        err.write(f"error: {error}\n")
        return 1
    if changed:
        save_state(state, args.state)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
