from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterable, Union

from shop.money import allocate, bp_of


@dataclass(frozen=True)
class PercentOff:
    code: str
    basis_points: int
    category: str | None = None
    sku: str | None = None

    def __post_init__(self) -> None:
        if not 0 < self.basis_points <= 10_000:
            raise ValueError("basis_points must be in 1..10000")

    def applies_to(self, item: PriceInput) -> bool:
        if self.sku is not None and item.sku != self.sku:
            return False
        if self.category is not None and item.category != self.category:
            return False
        return True


@dataclass(frozen=True)
class BuyXGetY:
    code: str
    sku: str
    buy: int
    free: int

    def __post_init__(self) -> None:
        if self.buy <= 0 or self.free <= 0:
            raise ValueError("buy and free must be positive")

    def free_units(self, quantity: int) -> int:
        return quantity // (self.buy + self.free) * self.free


@dataclass(frozen=True)
class AmountOff:
    code: str
    amount: int
    min_subtotal: int = 0

    def __post_init__(self) -> None:
        if self.amount <= 0:
            raise ValueError("amount must be positive")
        if self.min_subtotal < 0:
            raise ValueError("min_subtotal must not be negative")


Rule = Union[PercentOff, BuyXGetY, AmountOff]


@dataclass(frozen=True)
class PriceInput:
    sku: str
    category: str
    unit_price: int
    quantity: int


@dataclass
class LineQuote:
    sku: str
    quantity: int
    unit_price: int
    gross: int
    line_discount: int
    order_discount: int

    @property
    def discount(self) -> int:
        return self.line_discount + self.order_discount

    @property
    def net(self) -> int:
        return self.gross - self.discount


@dataclass
class Quote:
    lines: list[LineQuote]
    subtotal: int
    line_discount: int
    tier_discount: int
    order_discount: int
    tax: int
    total: int
    codes: list[str] = field(default_factory=list)

    @property
    def discount(self) -> int:
        return self.line_discount + self.tier_discount + self.order_discount

    @property
    def taxable(self) -> int:
        return self.subtotal - self.discount


class PricingEngine:
    def __init__(self, rules: Iterable[Rule] = (), tax_bp: int = 0) -> None:
        if tax_bp < 0:
            raise ValueError("tax_bp must not be negative")
        self.tax_bp = tax_bp
        self._rules: dict[str, Rule] = {}
        for rule in rules:
            self.add_rule(rule)

    @property
    def rules(self) -> list[Rule]:
        return list(self._rules.values())

    def add_rule(self, rule: Rule) -> None:
        if rule.code in self._rules:
            raise ValueError(f"duplicate rule code {rule.code}")
        self._rules[rule.code] = rule

    def remove_rule(self, code: str) -> Rule:
        return self._rules.pop(code)

    def _line_discount(self, item: PriceInput, gross: int, codes: list[str]) -> int:
        discount = 0
        for rule in self._rules.values():
            amount = 0
            if isinstance(rule, PercentOff) and rule.applies_to(item):
                amount = bp_of(gross, rule.basis_points)
            elif isinstance(rule, BuyXGetY) and rule.sku == item.sku:
                amount = rule.free_units(item.quantity) * item.unit_price
            if amount > 0:
                discount += amount
                if rule.code not in codes:
                    codes.append(rule.code)
        return min(discount, gross)

    def _order_discount(self, subtotal: int, remaining: int, codes: list[str]) -> int:
        discount = 0
        for rule in self._rules.values():
            if isinstance(rule, AmountOff) and subtotal >= rule.min_subtotal:
                discount += rule.amount
                codes.append(rule.code)
        return min(discount, remaining)

    def quote(self, items: Iterable[PriceInput], tier_bp: int = 0) -> Quote:
        codes: list[str] = []
        lines: list[LineQuote] = []
        for item in items:
            if item.quantity <= 0:
                raise ValueError(f"{item.sku}: quantity must be positive")
            gross = item.unit_price * item.quantity
            line_discount = self._line_discount(item, gross, codes)
            lines.append(LineQuote(item.sku, item.quantity, item.unit_price, gross, line_discount, 0))
        subtotal = sum(line.gross for line in lines)
        line_discount = sum(line.line_discount for line in lines)
        after_lines = subtotal - line_discount
        tier_discount = bp_of(after_lines, tier_bp)
        order_discount = self._order_discount(subtotal, after_lines - tier_discount, codes)
        shares = allocate(tier_discount + order_discount, [line.gross - line.line_discount for line in lines])
        for line, share in zip(lines, shares):
            line.order_discount = share
        taxable = after_lines - tier_discount - order_discount
        tax = bp_of(taxable, self.tax_bp)
        return Quote(lines, subtotal, line_discount, tier_discount, order_discount, tax, taxable + tax, codes)
