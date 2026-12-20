from __future__ import annotations

from dataclasses import dataclass

from shop.catalog import Catalog
from shop.errors import InactiveProductError, InvalidQuantityError
from shop.pricing import PriceInput, PricingEngine, Quote


@dataclass
class CartItem:
    sku: str
    quantity: int


class Cart:
    def __init__(self, customer_id: str, catalog: Catalog, max_quantity: int = 99) -> None:
        self.customer_id = customer_id
        self.catalog = catalog
        self.max_quantity = max_quantity
        self._items: dict[str, CartItem] = {}

    def __len__(self) -> int:
        return len(self._items)

    def __contains__(self, sku: object) -> bool:
        return sku in self._items

    def _check_quantity(self, sku: str, quantity: int) -> None:
        if quantity <= 0:
            raise InvalidQuantityError(f"{sku}: quantity must be positive")
        if quantity > self.max_quantity:
            raise InvalidQuantityError(f"{sku}: at most {self.max_quantity} per line")

    def add(self, sku: str, quantity: int = 1) -> CartItem:
        product = self.catalog.get(sku)
        if not product.active:
            raise InactiveProductError(sku)
        existing = self._items.get(sku)
        new_quantity = quantity + (existing.quantity if existing else 0)
        if quantity <= 0:
            raise InvalidQuantityError(f"{sku}: quantity must be positive")
        self._check_quantity(sku, new_quantity)
        item = CartItem(sku, new_quantity)
        self._items[sku] = item
        return item

    def set_quantity(self, sku: str, quantity: int) -> CartItem | None:
        if sku not in self._items:
            raise KeyError(sku)
        if quantity == 0:
            del self._items[sku]
            return None
        self._check_quantity(sku, quantity)
        self._items[sku].quantity = quantity
        return self._items[sku]

    def remove(self, sku: str) -> None:
        if sku not in self._items:
            raise KeyError(sku)
        del self._items[sku]

    def clear(self) -> None:
        self._items.clear()

    def items(self) -> list[CartItem]:
        return list(self._items.values())

    def is_empty(self) -> bool:
        return not self._items

    def item_count(self) -> int:
        return sum(item.quantity for item in self._items.values())

    def price_inputs(self) -> list[PriceInput]:
        inputs = []
        for item in self._items.values():
            product = self.catalog.get(item.sku)
            inputs.append(PriceInput(product.sku, product.category, product.unit_price, item.quantity))
        return inputs

    def totals(self, engine: PricingEngine, tier_bp: int = 0) -> Quote:
        return engine.quote(self.price_inputs(), tier_bp)
