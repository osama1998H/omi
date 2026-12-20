def round_half_even(numerator: int, denominator: int) -> int:
    if denominator == 0:
        raise ZeroDivisionError("denominator must not be zero")
    if denominator < 0:
        numerator, denominator = -numerator, -denominator
    quotient, remainder = divmod(numerator, denominator)
    doubled = remainder * 2
    if doubled > denominator or (doubled == denominator and quotient % 2 == 1):
        quotient += 1
    return quotient


def bp_of(amount: int, basis_points: int) -> int:
    return round_half_even(amount * basis_points, 10_000)


def allocate(amount: int, weights: list[int]) -> list[int]:
    if not weights:
        return []
    total_weight = sum(weights)
    if total_weight <= 0:
        shares = [0] * len(weights)
        shares[0] = amount
        return shares
    shares = [amount * weight // total_weight for weight in weights]
    remainders = [amount * weight % total_weight for weight in weights]
    leftover = amount - sum(shares)
    order = sorted(range(len(weights)), key=lambda index: (-remainders[index], index))
    for index in order[:leftover]:
        shares[index] += 1
    return shares


def format_cents(amount: int) -> str:
    sign = "-" if amount < 0 else ""
    major, minor = divmod(abs(amount), 100)
    return f"{sign}{major}.{minor:02d}"


def parse_cents(text: str) -> int:
    cleaned = text.strip()
    negative = cleaned.startswith("-")
    if negative:
        cleaned = cleaned[1:]
    if not cleaned:
        raise ValueError(f"invalid amount: {text!r}")
    major, _, minor = cleaned.partition(".")
    if not major.isdigit() or (minor and not minor.isdigit()) or len(minor) > 2:
        raise ValueError(f"invalid amount: {text!r}")
    cents = int(major) * 100 + int(minor.ljust(2, "0") or "0")
    return -cents if negative else cents
