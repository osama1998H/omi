Add multi-currency support to the `shop` package.

The shop keeps its books in a base currency, US dollars. Products can be priced in other currencies, customers buy in their own currency, invoices show both the customer's currency and the base currency, reports add everything up in the base currency, and saved state keeps the new data while still loading files written before this change. All existing behaviour for US-dollar-only shops stays the same, and the existing tests must keep passing.

All amounts stay integers in the minor unit of their currency (cents for USD, yen for JPY, fils for KWD). Never use `float` for money or rates.

## Currencies and exchange rates: new module `shop/currency.py`

- `BASE_CURRENCY = "USD"`.
- `CURRENCY_EXPONENTS: dict[str, int] = {"USD": 2, "EUR": 2, "GBP": 2, "CHF": 2, "JPY": 0, "KWD": 3}`. These are the only known currencies. Codes are case-sensitive, so `"usd"` is unknown.
- `class UnknownCurrencyError(ShopError, KeyError)`, where `ShopError` comes from `shop.errors`. Every case below that says "unknown currency" or "missing rate" raises this error.
- `exponent(code: str) -> int` returns the number of minor-unit digits. It raises `UnknownCurrencyError` for an unknown code.
- `format_amount(amount: int, code: str) -> str` formats a minor-unit amount with exactly `exponent(code)` decimals, using `.` as the separator, with no grouping and no currency code. A negative amount gets a leading `-`. Examples: `(1234, "USD") -> "12.34"`, `(-5, "EUR") -> "-0.05"`, `(1500, "JPY") -> "1500"`, `(1234, "KWD") -> "1.234"`.
- `format_amount` and `parse_amount` raise `UnknownCurrencyError` for an unknown code.
- `parse_amount(text: str, code: str) -> int` is the inverse. Fewer decimals than the exponent are padded (`("12.3", "USD") -> 1230`, `("7", "KWD") -> 7000`). More decimals than the exponent raise `ValueError` (this includes any decimals for JPY). Text that is not a number also raises `ValueError`. Surrounding whitespace and a leading `-` are allowed.
- A rate is a `decimal.Decimal`: the number of major units of a currency that equal one US dollar. For example, `EUR` at `Decimal("0.9")` means 1 USD = 0.9 EUR, and `JPY` at `Decimal("150")` means 1 USD = 150 JPY.
- `to_base(amount: int, code: str, rate: Decimal) -> int` converts a minor-unit amount in `code` to USD cents at `rate`.
- `from_base(amount: int, code: str, rate: Decimal) -> int` converts USD cents to minor units of `code` at `rate`.
- `class ExchangeRates`:
  - `ExchangeRates(rates: Mapping[str, Decimal | str | int] | None = None)` calls `set_rate` for each entry.
  - `set_rate(code, rate) -> None` accepts a `Decimal`, a `str` or an `int`, and stores it as a `Decimal`. It raises `UnknownCurrencyError` for an unknown code, `TypeError` for any other type of rate (including `float` and `bool`), and `ValueError` for a string that is not a finite decimal number (for example `"abc"` or `"NaN"`), and `ValueError` for a rate that is not greater than zero. For `"USD"`, it raises `ValueError` for any rate other than 1. Setting a rate again replaces the old one.
  - `rate(code) -> Decimal`. For `"USD"` this is always `Decimal("1")`. A known currency with no rate set, or an unknown code, raises `UnknownCurrencyError`.
  - `currencies() -> list[str]` lists every currency that has a rate, including `"USD"`, sorted.
  - `convert(amount: int, from_code: str, to_code: str) -> int`. When the codes are equal, it returns `amount` unchanged (the code must still be known). Otherwise it raises `UnknownCurrencyError` if either side has no rate.
  - `to_dict() -> dict[str, str]` maps every non-USD currency that has a rate to `str(rate)`. `ExchangeRates.from_dict(data)` (a classmethod) rebuilds an equal table from that dict.

**Rounding rule, used everywhere a conversion happens.** Compute the converted value exactly, using rational arithmetic (for example `fractions.Fraction`) and not floating point or a limited-precision `Decimal` context. Then round once to an integer number of minor units of the target currency, with ties going to the even integer (banker's rounding). The exact value of a conversion from currency `A` to currency `B` is
`amount * 10**exponent(B) * rate(B) / (10**exponent(A) * rate(A))`.
`to_base` and `from_base` are this formula with USD on one side, where the USD rate is 1. `convert` between two non-USD currencies uses the formula directly with a single rounding. It does not round to USD along the way.

Examples, with EUR 0.9 and JPY 150: 225 USD cents → 202 EUR cents (202.5 rounds to the even 202). 3 USD cents → 4 JPY (4.5 → 4). 7 USD cents → 10 JPY (10.5 → 10). 100 EUR cents → 167 JPY (exactly 166.67).

## Products, customers and carts

- `Product` gets a new last field, `currency: str = "USD"`, and `unit_price` is in that currency. Constructing a `Product` with an unknown currency raises `UnknownCurrencyError`.
- `Customer` gets a new last field, `currency: str = "USD"`, which is the currency the customer buys in.
- `CustomerRegistry.register(name, email, tier=Tier.STANDARD, currency="USD")` raises `UnknownCurrencyError` for an unknown currency.
- New method `CustomerRegistry.set_currency(customer_id, currency) -> Customer` raises `UnknownCurrencyError` for an unknown currency and `UnknownCustomerError` for an unknown customer.
- `Cart(customer_id, catalog, max_quantity=99, currency="USD")` gets a `currency` attribute. An unknown currency raises `UnknownCurrencyError`.
- `Cart.price_inputs(rates: ExchangeRates | None = None)` converts each product's `unit_price` from the product's currency to the cart's currency with `rates.convert`. This is one rounding per unit price. The quantity is applied after the conversion, so a USD 2.25 product at EUR 0.9 is 202 EUR cents per unit and 404 for two units. `rates=None` means `ExchangeRates()`, which holds only USD.
- `Cart.totals(engine, tier_bp=0, rates=None)` returns a quote in the cart's currency, from `engine.quote(self.price_inputs(rates), tier_bp, currency=self.currency, rates=rates)`.

## Pricing

- `PricingEngine.quote(items, tier_bp=0, currency="USD", rates=None)`. The `unit_price` of every `PriceInput` is already in `currency`.
- `Quote` gets a new last field, `currency: str = "USD"`, set to the quote's currency.
- Percentage rules, buy-X-get-Y rules, tier discounts and tax behave exactly as before, in the quote currency.
- `AmountOff.amount` and `AmountOff.min_subtotal` are always USD cents. When the quote currency is not USD, convert each of the two separately into the quote currency with `rates.convert(value, "USD", currency)` before you use them. The subtotal is compared with the converted `min_subtotal`.
- `rates=None` means `ExchangeRates()`. A conversion that needs a missing rate raises `UnknownCurrencyError`.

## Checkout and orders

- `Checkout(catalog, inventory, customers, engine, gateway=None, bus=None, clock=date.today, rates=None)` gets a `rates` attribute, which is `ExchangeRates()` when `None` is passed. `quote` and `place_order` use `checkout.rates`.
- `Checkout.new_cart(customer_id)` returns a cart whose currency is the customer's currency.
- `Order` gets two new last fields:
  - `currency: str = "USD"`, the order's currency, which is the cart's currency;
  - `exchange_rate: Decimal = Decimal("1")`, which is `checkout.rates.rate(order.currency)` when the order is placed. Changing rates later does not change existing orders.
- `Order` gets a new read-only property, `base_total -> int`, equal to `to_base(order.total, order.currency, order.exchange_rate)`.
- Every amount on an order and its lines is in the order's currency.
- If the order's currency has no rate, `place_order` raises `UnknownCurrencyError`. In that case nothing is reserved, charged or recorded, and the cart is left unchanged.
- `Charge` and `Refund` each get a new last field, `currency: str = "USD"`.
- `FakeGateway.charge(amount, reference, currency="USD")` and `FakeGateway.refund(payment_ref, amount, currency="USD")` record that currency.
- `place_order` charges `order.total` in the order's currency. `cancel` and `refund` refund `order.total` in the order's currency.
- The `"order.placed"` event payload keeps `order_id`, `customer_id` and `total`, and adds `currency` (the order's currency) and `base_total` (`order.base_total`).

## Invoices

- `render_text`: every money amount, including line unit prices, line amounts, `Subtotal`, `Discount` and `Tax`, is formatted with `format_amount(amount, order.currency)`. The total line becomes `Total: <amount> <CUR>`, for example `Total: 59.85 USD` or `Total: 3400 JPY`.
- For an order whose currency is not USD, these two lines follow the total line directly, in this order:
  - `Total (USD): <format_amount(order.base_total, "USD")> USD`
  - `Rate: 1 USD = <str(order.exchange_rate)> <CUR>`
  USD orders do not get these two lines.
- `invoice_dict` and `render_json` add four keys for every order:
  - `"currency"`, the order's currency;
  - `"exchange_rate"`, set to `str(order.exchange_rate)`;
  - `"base_currency"`, always `"USD"`;
  - `"base_total"`, set to `order.base_total`.
  All the other amounts stay in the order's currency.

## Reports

- Every money figure from `summary`, `revenue_by_day`, `revenue_by_customer`, `revenue_by_sku`, `top_products` and `render_summary` is in USD cents.
- Convert each figure on its own with `to_base(amount, order.currency, order.exchange_rate)`, using the order's stored rate and not today's rates, and then add the converted values. Do not add first and convert after.
  - `summary` converts each order's `subtotal`, `discount`, `tax` and `total` separately.
  - `revenue_by_day` and `revenue_by_customer` convert each order's `total`.
  - `revenue_by_sku` and `top_products` convert each line's `net`.
  - `average_order` is computed from the converted revenue, as before.
- Which orders count is unchanged: only paid and shipped orders.
- New function `revenue_by_currency(orders) -> dict[str, int]` returns, for counted orders only, the sum of `order.total` in each order's own currency, keyed by currency code and sorted by code.
- `render_summary` keeps its existing lines, which are now in USD. When at least one order counts, it ends with the line `By currency:`, followed by one line per currency in code order: `  <CUR>: <format_amount(sum, CUR)>`.

## Persistence

- `storage.SCHEMA_VERSION = 2`. `save_state` always writes version 2. The saved data adds these keys:
  - `"currency"` on each product, customer and order;
  - `"exchange_rate"` on each order, as `str(rate)`;
  - a top-level `"rates"`, the output of `ExchangeRates.to_dict()`.
- `ShopState` gets a new last field, `rates: ExchangeRates`, which defaults to an empty `ExchangeRates()`.
- `state_from_dict` and `load_state` accept version 1 and version 2 data. Missing `"version"` means 1. In older data, a missing `currency` means `"USD"`, a missing `exchange_rate` means `Decimal("1")`, and missing `rates` means no rates other than USD. A loaded `exchange_rate` is a `Decimal`.
- Any other version, including 3 or a non-integer, raises `ValueError`.
- A file written by the previous code loads unchanged, and saving it again writes version 2.

## Command line

- `add-product SKU NAME PRICE [--category C] [--currency CUR]` parses `PRICE` with `parse_amount` in that currency (USD by default).
- `set-price SKU PRICE` parses `PRICE` in the product's currency.
- `products` prints the price column as `format_amount(unit_price, currency)`. Products not priced in USD add a space and the code, for example `J-1\tTea\t1500 JPY\tgeneral`. USD lines are unchanged.
- `add-customer NAME EMAIL [--tier T] [--currency CUR]` registers the customer with that currency.
- New command `set-rate CUR RATE` stores the rate, given as a decimal string, in the state's rates, saves the state, and prints `1 USD = <RATE> <CUR>`.
- New command `rates` prints one line `CUR\tRATE` (using `str(rate)`) for each non-USD rate, sorted by code.
- An unknown currency or an invalid rate makes the command print `error: ...` to stderr and exit with code 1, without saving.

## Package exports

`shop` exports `ExchangeRates`, `UnknownCurrencyError` and `BASE_CURRENCY`, in addition to its current exports.
