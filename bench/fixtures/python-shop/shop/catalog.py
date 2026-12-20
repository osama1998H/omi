from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Iterable, Iterator

from shop.errors import DuplicateError, UnknownSKUError


@dataclass(frozen=True)
class Product:
    sku: str
    name: str
    unit_price: int
    category: str = "general"
    active: bool = True
    tags: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not self.sku or not self.sku.strip():
            raise ValueError("sku must not be empty")
        if not self.name.strip():
            raise ValueError("name must not be empty")
        if self.unit_price < 0:
            raise ValueError("unit_price must not be negative")

    def matches(self, text: str) -> bool:
        needle = text.casefold()
        if needle in self.name.casefold() or needle in self.sku.casefold():
            return True
        return any(needle in tag.casefold() for tag in self.tags)


class Catalog:
    def __init__(self, products: Iterable[Product] = ()) -> None:
        self._products: dict[str, Product] = {}
        for product in products:
            self.add(product)

    def __contains__(self, sku: object) -> bool:
        return sku in self._products

    def __len__(self) -> int:
        return len(self._products)

    def __iter__(self) -> Iterator[Product]:
        return iter(self.products(include_inactive=True))

    def add(self, product: Product) -> Product:
        if product.sku in self._products:
            raise DuplicateError(f"duplicate sku {product.sku}")
        self._products[product.sku] = product
        return product

    def get(self, sku: str) -> Product:
        try:
            return self._products[sku]
        except KeyError:
            raise UnknownSKUError(sku) from None

    def _replace(self, sku: str, **changes: object) -> Product:
        updated = replace(self.get(sku), **changes)
        self._products[sku] = updated
        return updated

    def update_price(self, sku: str, unit_price: int) -> Product:
        if unit_price < 0:
            raise ValueError("unit_price must not be negative")
        return self._replace(sku, unit_price=unit_price)

    def rename(self, sku: str, name: str) -> Product:
        return self._replace(sku, name=name)

    def deactivate(self, sku: str) -> Product:
        return self._replace(sku, active=False)

    def activate(self, sku: str) -> Product:
        return self._replace(sku, active=True)

    def products(self, include_inactive: bool = False) -> list[Product]:
        chosen = [p for p in self._products.values() if include_inactive or p.active]
        return sorted(chosen, key=lambda p: p.sku)

    def by_category(self, category: str) -> list[Product]:
        return [p for p in self.products() if p.category == category]

    def categories(self) -> list[str]:
        return sorted({p.category for p in self.products()})

    def search(self, text: str) -> list[Product]:
        return [p for p in self.products() if p.matches(text)]
