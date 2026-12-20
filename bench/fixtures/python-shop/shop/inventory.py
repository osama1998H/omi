from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping

from shop.errors import InvalidQuantityError, OutOfStockError


@dataclass(frozen=True)
class Reservation:
    id: str
    sku: str
    quantity: int
    order_ref: str


class Inventory:
    def __init__(self, levels: Mapping[str, int] | None = None) -> None:
        self._on_hand: dict[str, int] = {}
        self._reservations: dict[str, Reservation] = {}
        self._next = 1
        for sku, quantity in (levels or {}).items():
            if quantity < 0:
                raise InvalidQuantityError(f"{sku}: negative stock")
            self._on_hand[sku] = quantity

    def receive(self, sku: str, quantity: int) -> int:
        if quantity <= 0:
            raise InvalidQuantityError(f"{sku}: quantity must be positive")
        self._on_hand[sku] = self._on_hand.get(sku, 0) + quantity
        return self._on_hand[sku]

    def adjust(self, sku: str, delta: int) -> int:
        new_level = self._on_hand.get(sku, 0) + delta
        if new_level < self.reserved(sku):
            raise InvalidQuantityError(f"{sku}: adjustment below reserved stock")
        self._on_hand[sku] = new_level
        return new_level

    def on_hand(self, sku: str) -> int:
        return self._on_hand.get(sku, 0)

    def reserved(self, sku: str) -> int:
        return sum(r.quantity for r in self._reservations.values() if r.sku == sku)

    def available(self, sku: str) -> int:
        return self.on_hand(sku) - self.reserved(sku)

    def reserve(self, sku: str, quantity: int, order_ref: str) -> Reservation:
        if quantity <= 0:
            raise InvalidQuantityError(f"{sku}: quantity must be positive")
        available = self.available(sku)
        if quantity > available:
            raise OutOfStockError(sku, quantity, available)
        reservation = Reservation(f"R{self._next:05d}", sku, quantity, order_ref)
        self._next += 1
        self._reservations[reservation.id] = reservation
        return reservation

    def reserve_all(self, items: Mapping[str, int], order_ref: str) -> list[Reservation]:
        for sku, quantity in items.items():
            if quantity <= 0:
                raise InvalidQuantityError(f"{sku}: quantity must be positive")
            available = self.available(sku)
            if quantity > available:
                raise OutOfStockError(sku, quantity, available)
        return [self.reserve(sku, quantity, order_ref) for sku, quantity in items.items()]

    def reservations(self, order_ref: str | None = None) -> list[Reservation]:
        found = [r for r in self._reservations.values() if order_ref is None or r.order_ref == order_ref]
        return sorted(found, key=lambda r: r.id)

    def release(self, reservation_id: str) -> Reservation:
        try:
            return self._reservations.pop(reservation_id)
        except KeyError:
            raise KeyError(reservation_id) from None

    def release_order(self, order_ref: str) -> int:
        released = self.reservations(order_ref)
        for reservation in released:
            del self._reservations[reservation.id]
        return len(released)

    def commit_order(self, order_ref: str) -> dict[str, int]:
        committed: dict[str, int] = {}
        for reservation in self.reservations(order_ref):
            self._on_hand[reservation.sku] -= reservation.quantity
            committed[reservation.sku] = committed.get(reservation.sku, 0) + reservation.quantity
            del self._reservations[reservation.id]
        return committed

    def restock(self, items: Mapping[str, int]) -> None:
        for sku, quantity in items.items():
            if quantity > 0:
                self.receive(sku, quantity)

    def low_stock(self, threshold: int) -> list[str]:
        return sorted(sku for sku in self._on_hand if self.available(sku) <= threshold)

    def levels(self) -> dict[str, int]:
        return dict(sorted(self._on_hand.items()))
