from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Iterable

from shop.errors import DuplicateError, UnknownCustomerError


class Tier(str, Enum):
    STANDARD = "standard"
    SILVER = "silver"
    GOLD = "gold"


TIER_DISCOUNT_BP: dict[Tier, int] = {Tier.STANDARD: 0, Tier.SILVER: 500, Tier.GOLD: 1000}


@dataclass
class Customer:
    id: str
    name: str
    email: str
    tier: Tier = Tier.STANDARD

    @property
    def discount_bp(self) -> int:
        return TIER_DISCOUNT_BP[self.tier]


def normalize_email(email: str) -> str:
    cleaned = email.strip().casefold()
    local, at, domain = cleaned.partition("@")
    if not at or not local or "." not in domain or domain.startswith(".") or domain.endswith("."):
        raise ValueError(f"invalid email: {email!r}")
    return cleaned


class CustomerRegistry:
    def __init__(self, customers: Iterable[Customer] = ()) -> None:
        self._customers: dict[str, Customer] = {}
        self._next = 1
        for customer in customers:
            self.add(customer)

    def __len__(self) -> int:
        return len(self._customers)

    def __contains__(self, customer_id: object) -> bool:
        return customer_id in self._customers

    def add(self, customer: Customer) -> Customer:
        if customer.id in self._customers:
            raise DuplicateError(f"duplicate customer {customer.id}")
        if self.find_by_email(customer.email) is not None:
            raise DuplicateError(f"duplicate email {customer.email}")
        self._customers[customer.id] = customer
        if customer.id.startswith("C") and customer.id[1:].isdigit():
            self._next = max(self._next, int(customer.id[1:]) + 1)
        return customer

    def register(self, name: str, email: str, tier: Tier = Tier.STANDARD) -> Customer:
        if not name.strip():
            raise ValueError("name must not be empty")
        customer = Customer(id=f"C{self._next:04d}", name=name.strip(), email=normalize_email(email), tier=Tier(tier))
        return self.add(customer)

    def get(self, customer_id: str) -> Customer:
        try:
            return self._customers[customer_id]
        except KeyError:
            raise UnknownCustomerError(customer_id) from None

    def find_by_email(self, email: str) -> Customer | None:
        wanted = email.strip().casefold()
        for customer in self._customers.values():
            if customer.email.casefold() == wanted:
                return customer
        return None

    def set_tier(self, customer_id: str, tier: Tier) -> Customer:
        customer = self.get(customer_id)
        customer.tier = Tier(tier)
        return customer

    def all(self) -> list[Customer]:
        return sorted(self._customers.values(), key=lambda c: c.id)
