Add returns and store credit to the `shop` package.

The shop already supports several currencies (it keeps its books in US dollars and every order has its own currency and exchange-rate snapshot). Customers can now send goods back and get money back, either on the original payment or as store credit. Each customer has a store-credit balance in the customer's own currency. The balance is issued by returns and can be spent at checkout. Invoices show the credit and the returns, reports show returns and the outstanding credit in US dollars, saved state keeps the new data while still loading files written before this change, and the command line can record returns and credit. All existing behaviour stays the same when no return or credit is used, and the existing tests must keep passing.

All amounts stay integers in the minor unit of their currency. Never use `float` for money or rates. Every conversion uses `ExchangeRates.convert` (one rounding, ties to the even integer) or `to_base`, as defined for multi-currency support.

## Errors: `shop/errors.py`

- `class InvalidReturnError(ShopError, ValueError)`.
- `class StoreCreditError(ShopError, ValueError)`.
- `class UnknownReturnError(ShopError, KeyError)`.

## Store credit on customers

- `Customer` gets a new last field, `credit: int = 0`, the store-credit balance in minor units of `customer.currency`.
- `CustomerRegistry.credit_balance(customer_id) -> int` returns the balance. It raises `UnknownCustomerError` for an unknown customer.
- `CustomerRegistry.add_credit(customer_id, amount) -> Customer` adds `amount` to the balance and returns the customer. `UnknownCustomerError` for an unknown customer. `amount` must be an `int` (not a `bool`) greater than zero, otherwise `StoreCreditError`.
- `CustomerRegistry.spend_credit(customer_id, amount) -> Customer` subtracts `amount`. The same checks as `add_credit` apply, and an amount larger than the balance raises `StoreCreditError`. After any error the balance is unchanged.
- `CustomerRegistry.set_currency(customer_id, currency)` keeps its current behaviour and checks, and then raises `StoreCreditError` when the customer's balance is not zero and `currency` differs from the customer's current currency. The currency is not changed in that case. Setting the same currency is always allowed. A customer's balance is never converted.

## Returns and orders: `shop/checkout.py`

- `Order` gets a new last field, `credit_applied: int = 0`: the part of `order.total` that was paid with store credit, in the order's currency.
- New dataclass `Return`, defined in `shop.checkout`, with these fields in this order:
  `id: str`, `order_id: str`, `customer_id: str`, `items: dict[str, int]` (SKU to returned quantity), `amount: int` (the refund, in the order's currency), `currency: str` (the order's currency), `refund_to: str` (`"gateway"` or `"credit"`), `gateway_amount: int = 0` (the part sent back through the gateway, in the order's currency), `credit_amount: int = 0` (the part issued as store credit, in `credit_currency`), `credit_currency: str = "USD"` (the customer's currency when the return was made), `restock: bool = True`, `placed_on: str = ""` (ISO date from the checkout clock).
- `Checkout.place_order(cart, use_credit=False)`. With `use_credit=False` behaviour is exactly as before. With `use_credit=True`:
  - If the order's currency differs from the customer's currency, it raises `StoreCreditError`. Nothing is reserved, charged or recorded and the cart is left unchanged. This check happens before any other effect and applies even when the balance is zero.
  - `credit_applied` is `min(customer balance, order.total)`. If that is 0, the order is placed as if `use_credit` were false.
  - The gateway is charged `order.total - credit_applied`, in the order's currency. When that amount is 0 the gateway is not called and `order.payment_ref` stays `None`.
  - The balance goes down by `credit_applied` only after the charge succeeded. If the payment is declined, the balance is unchanged and nothing is recorded.
  - The `"order.placed"` event payload adds `credit_applied` (always present, 0 when no credit was used).
- `Checkout.cancel(order_id)` refunds the gateway `order.total - order.credit_applied` instead of `order.total` (it skips the gateway call when `payment_ref` is `None` or that amount is 0 while `credit_applied` is greater than 0). When `credit_applied` is greater than 0 it also gives the credit back to the customer: `add_credit(customer_id, rates.convert(order.credit_applied, order.currency, customer.currency))`, skipped if that is 0. All the checks and conversions happen before any state changes. With `credit_applied == 0`, `cancel` behaves as before.
- `Checkout.refund(order_id)` (the existing whole-order refund) refunds the gateway `order.total - order.credit_applied` the same way and also gives `credit_applied` back as credit the same way. It raises `InvalidOrderStateError` (before any effect) when the order already has one or more returns.
- `Checkout.return_items(order_id, items, refund_to="gateway", restock=True) -> Return`. `items` maps SKU to quantity to send back. Checks, in this order, each leaving everything unchanged when it fails:
  1. unknown order: `UnknownOrderError`;
  2. the order is not `SHIPPED`: `InvalidOrderStateError`;
  3. `refund_to` not `"gateway"` or `"credit"`, `items` empty, a SKU that is not on the order, a quantity that is not an `int` (a `bool` is not) or is less than 1, or a quantity larger than what is still returnable for that SKU (ordered quantity minus the quantities of earlier returns): `InvalidReturnError`.
  The return gets the next id, `R0001`, `R0002`, ... (counting all returns of the checkout), and the amount below.
- **Refund amount.** For an order, let `T = order.total` and, per SKU, `net` is the sum of `line.net` of the order lines of that SKU and `qty` is the sum of their quantities. Let `W` be the sum of `net` over all SKUs. For a returned-so-far map `r` (SKU to units), the cumulative refund is `C(r) = T * V / W` rounded once, with ties to the even integer, using exact rational arithmetic, where `V = sum(net * r[sku] / qty)`. If `W == 0`, `C(r)` is `T` when every unit is returned and 0 otherwise. A return's `amount` is `C(after) - C(before)`, where `before` counts the earlier returns of the order and `after` also counts this one. So the tax and the order-level discount are shared out in proportion to the lines, the sum of all return amounts of an order never exceeds `order.total`, and returning every unit refunds exactly `order.total` in total.
- **Where the money goes.** The gateway can only be given back what it was charged. Let `gateway_left = order.total - order.credit_applied - (sum of gateway_amount of the earlier returns of the order)`.
  - `refund_to="credit"`: `gateway_amount = 0` and the whole amount is issued as credit.
  - `refund_to="gateway"`: `gateway_amount = min(amount, gateway_left)`, and anything beyond that (`amount - gateway_amount`) is issued as credit.
  - The credit part is converted from the order's currency into the customer's current currency with `checkout.rates.convert(part, order.currency, customer.currency)`. The result is `credit_amount`, and `credit_currency` is the customer's currency. If this needs a missing rate, `UnknownCurrencyError` is raised before any effect.
  - If `gateway_amount > 0` and the order has a `payment_ref`, call `gateway.refund(order.payment_ref, gateway_amount, currency=order.currency)`. If that raises, nothing else happens and nothing is recorded. If `credit_amount > 0`, `add_credit` it to the customer.
  - If `restock` is true, put the returned quantities back with `inventory.restock(items)`.
  - Record the return and publish the event `"order.returned"` with the payload keys `return_id`, `order_id`, `customer_id`, `amount`, `currency`, `base_amount` (`to_base(amount, order.currency, order.exchange_rate)`), `refund_to`, `credit_amount`, `credit_currency`.
  - The order's status is not changed by a return.
- `Checkout.returns() -> list[Return]` is all returns sorted by id. `Checkout.returns_for(order_id) -> list[Return]` is the returns of one order, sorted by id. `Checkout.get_return(return_id) -> Return` raises `UnknownReturnError` for an unknown id.
- `Checkout.add_return(ret) -> Return` records an existing return (used when loading state), like `add_order`. A duplicate id raises `ValueError`. The next generated id continues after the highest numeric id, like orders do.

## Invoices: `shop/invoices.py`

- `render_text(order, customer, returns=None)`, `invoice_lines`, `invoice_dict(order, customer, returns=None)` and `render_json(order, customer, returns=None)` take an optional iterable of `Return` objects. Only returns whose `order_id` equals the order's id are used, sorted by id. The other lines keep their format.
- `render_text` adds lines at the very end, after the `Codes:` line if there is one. Amounts are formatted with `format_amount(amount, order.currency)` followed by a space and the order's currency code:
  - when `order.credit_applied > 0`: `Credit applied: <amount> <CUR>` and then `Charged: <order.total - credit_applied> <CUR>`;
  - when the order has at least one return: one line `Return <id>: <amount> <CUR>` for each, and then `Net total: <order.total - sum of return amounts> <CUR>`.
- `invoice_dict` and `render_json` add four keys for every order, with or without returns:
  - `"credit_applied"`: `order.credit_applied`;
  - `"returns"`: a list, sorted by id, of `{"id": ..., "amount": ..., "refund_to": ...}` (empty when there are none);
  - `"returned_total"`: the sum of the return amounts of this order (0 when none);
  - `"net_total"`: `order.total - returned_total`.

## Reports: `shop/reports.py`

- `return_total(orders, returns) -> int` is in USD cents. It adds up, for each return in `returns` whose `order_id` belongs to a counted order of `orders` (paid or shipped), `to_base(ret.amount, order.currency, order.exchange_rate)` using that order's stored rate. Convert each return on its own, then add.
- `net_revenue(orders, returns) -> int` is `summary(orders).revenue - return_total(orders, returns)`.
- `credit_liability(customers, rates=None) -> int` is the USD cents the shop owes in store credit. `customers` is an iterable of `Customer`. Each customer with a balance above 0 is converted on its own with `to_base(balance, customer.currency, rates.rate(customer.currency))` using the given rates (`None` means `ExchangeRates()`), and the results are added. A customer with a positive balance in a currency with no rate raises `UnknownCurrencyError`. A customer with a zero balance needs no rate.
- `render_summary(orders, returns=None, customers=None, rates=None)`. With no extra arguments the output is exactly as before. Extra lines go at the very end, in this order, all in USD formatted with `format_amount(value, "USD")`:
  - when `returns` is given and at least one of them belongs to a counted order: `Returns: <return_total>` and then `Net revenue: <net_revenue>`;
  - when `customers` is given and `credit_liability(customers, rates)` is greater than 0: `Store credit: <credit_liability>`.
- Every other report function is unchanged.

## Persistence: `shop/storage.py`

- `SCHEMA_VERSION = 3`. `save_state` always writes version 3. The saved data adds `"credit"` on each customer, `"credit_applied"` on each order, and a top-level `"returns"`: a list sorted by return id of objects with the keys `id`, `order_id`, `customer_id`, `items` (SKU to quantity), `amount`, `currency`, `refund_to`, `gateway_amount`, `credit_amount`, `credit_currency`, `restock`, `placed_on`.
- `ShopState` gets a new last field, `returns: list[Return]`, which defaults to an empty list.
- `state_from_dict` and `load_state` accept versions 1, 2 and 3. A missing `"version"` means 1. In older data a missing `credit` means 0, a missing `credit_applied` means 0, and a missing `returns` means no returns. Any other version (4, `"3"`, `2.0`, ...) raises `ValueError`.
- A file written by the previous code loads unchanged, and saving it again writes version 3.

## Command line: `shop/cli.py`

The command line has no gateway: recording a return only updates the saved state and never calls a payment gateway. Orders in the saved state have their stored status, rate and currency, and `return` follows the same rules as `Checkout.return_items` (the saved rates are used for conversions).

- `return ORDER_ID SKU=QTY [SKU=QTY ...] [--credit] [--no-restock]` records a return. Without `--credit` the refund goes to the gateway (`refund_to="gateway"`) and with it to store credit. `--no-restock` sets `restock=False`. It saves the state and prints `returned <id>: <amount> <CUR> to <gateway|credit>`, where the amount is `format_amount(amount, order currency)`. An item that is not `SKU=QTY` with an integer `QTY`, or a SKU given twice, is an error.
- `returns [ORDER_ID]` prints one line per return, sorted by id: `<id>\t<order_id>\t<amount> <CUR>\t<refund_to>`. With an order id only the returns of that order are listed. An unknown order is an error.
- `credit [CUSTOMER_ID]` prints one line per customer: `<id>\t<name>\t<balance> <CUR>` with the balance formatted in the customer's currency. Without an id it lists the customers whose balance is above 0, sorted by id. With an id it prints that customer's line, even at zero. An unknown customer is an error.
- `grant-credit CUSTOMER_ID AMOUNT` parses `AMOUNT` with `parse_amount` in the customer's currency, adds it as credit, saves the state and prints `<id> credit now <balance> <CUR>`.
- `report` now prints `render_summary(orders, returns, customers, rates)` from the state, and `invoice` passes the state's returns to the renderers.
- Any error (including the ones above and unknown orders, SKUs or customers) prints `error: ...` to stderr and exits with code 1 without saving.

## Package exports

`shop` exports `Return`, `StoreCreditError`, `InvalidReturnError` and `UnknownReturnError`, in addition to its current exports.
