import io
import json
from decimal import Decimal

from shop.catalog import Catalog, Product
from shop.checkout import Order, OrderLine, OrderStatus, Return
from shop.cli import main
from shop.currency import ExchangeRates
from shop.customers import CustomerRegistry
from shop.inventory import Inventory
from shop.storage import ShopState, load_state, save_state


def run(state, *argv):
    out, err = io.StringIO(), io.StringIO()
    code = main(["--state", str(state), *argv], out=out, err=err)
    return code, out.getvalue(), err.getvalue()


def seed(path, status=OrderStatus.SHIPPED):
    customers = CustomerRegistry()
    customers.register("Ada", "ada@example.com")
    customers.register("Ben", "ben@example.com", currency="EUR")
    orders = [
        Order(
            id="O0001",
            customer_id="C0002",
            lines=[OrderLine("TEA", "Tea", 2, 202, 404, 0), OrderLine("CUP", "Cup", 1, 1000, 1000, 0)],
            subtotal=1404,
            discount=0,
            tax=140,
            total=1544,
            placed_on="2026-05-01",
            status=status,
            payment_ref="PAY-0001",
            currency="EUR",
            exchange_rate=Decimal("0.9"),
        ),
        Order(
            id="O0002",
            customer_id="C0001",
            lines=[OrderLine("TEA", "Tea", 2, 225, 450, 0)],
            subtotal=450,
            discount=0,
            tax=45,
            total=495,
            placed_on="2026-05-02",
            status=OrderStatus.SHIPPED,
            payment_ref="PAY-0002",
        ),
    ]
    state = ShopState(
        Catalog([Product("TEA", "Tea", 225), Product("CUP", "Cup", 1000, currency="EUR")]),
        customers,
        Inventory({"TEA": 10, "CUP": 10}),
        orders,
        ExchangeRates({"EUR": "0.9"}),
    )
    save_state(state, path)
    return state


def test_return_to_gateway(tmp_path):
    path = tmp_path / "shop.json"
    seed(path)
    assert run(path, "return", "O0001", "TEA=1") == (0, "returned R0001: 2.22 EUR to gateway\n", "")
    state = load_state(path)
    assert state.inventory.on_hand("TEA") == 11
    assert state.customers.get("C0002").credit == 0
    ret = state.returns[0]
    assert (ret.id, ret.order_id, ret.amount, ret.currency, ret.refund_to) == ("R0001", "O0001", 222, "EUR", "gateway")
    assert (ret.gateway_amount, ret.credit_amount) == (222, 0)
    assert json.loads(path.read_text())["version"] == 3


def test_return_to_credit_and_no_restock(tmp_path):
    path = tmp_path / "shop.json"
    seed(path)
    code, out, err = run(path, "return", "O0001", "CUP=1", "--credit", "--no-restock")
    assert (code, out, err) == (0, "returned R0001: 11.00 EUR to credit\n", "")
    state = load_state(path)
    assert state.customers.get("C0002").credit == 1100
    assert state.inventory.on_hand("CUP") == 10
    assert state.returns[0].restock is False
    assert state.returns[0].credit_currency == "EUR"


def test_second_return_continues_ids_and_cumulative_amounts(tmp_path):
    path = tmp_path / "shop.json"
    seed(path)
    run(path, "return", "O0001", "TEA=1")
    assert run(path, "return", "O0001", "TEA=1", "CUP=1")[1] == "returned R0002: 13.22 EUR to gateway\n"
    assert [r.id for r in load_state(path).returns] == ["R0001", "R0002"]


def test_return_errors_do_not_save(tmp_path):
    path = tmp_path / "shop.json"
    seed(path)
    before = path.read_text()
    bad = [
        ("O9999", "TEA=1"),
        ("O0001", "TEA"),
        ("O0001", "TEA=x"),
        ("O0001", "TEA=0"),
        ("O0001", "TEA=3"),
        ("O0001", "NOPE=1"),
        ("O0001", "TEA=1", "TEA=1"),
    ]
    for args in bad:
        code, out, err = run(path, "return", *args)
        assert code == 1 and out == "" and err.startswith("error:"), args
    assert path.read_text() == before


def test_return_needs_a_shipped_order(tmp_path):
    path = tmp_path / "shop.json"
    seed(path, status=OrderStatus.PAID)
    before = path.read_text()
    code, _, err = run(path, "return", "O0001", "TEA=1")
    assert code == 1 and err.startswith("error:")
    assert path.read_text() == before


def test_returns_listing(tmp_path):
    path = tmp_path / "shop.json"
    seed(path)
    assert run(path, "returns") == (0, "", "")
    run(path, "return", "O0001", "TEA=1")
    run(path, "return", "O0002", "TEA=2", "--credit")
    assert run(path, "returns") == (0, "R0001\tO0001\t2.22 EUR\tgateway\nR0002\tO0002\t4.95 USD\tcredit\n", "")
    assert run(path, "returns", "O0002") == (0, "R0002\tO0002\t4.95 USD\tcredit\n", "")
    assert run(path, "returns", "O0001")[1] == "R0001\tO0001\t2.22 EUR\tgateway\n"
    code, _, err = run(path, "returns", "O9999")
    assert code == 1 and err.startswith("error:")


def test_credit_listing_and_grant(tmp_path):
    path = tmp_path / "shop.json"
    seed(path)
    assert run(path, "credit") == (0, "", "")
    assert run(path, "credit", "C0001") == (0, "C0001\tAda\t0.00 USD\n", "")
    assert run(path, "grant-credit", "C0002", "5.5") == (0, "C0002 credit now 5.50 EUR\n", "")
    assert run(path, "grant-credit", "C0002", "1") == (0, "C0002 credit now 6.50 EUR\n", "")
    assert run(path, "credit") == (0, "C0002\tBen\t6.50 EUR\n", "")
    run(path, "grant-credit", "C0001", "2")
    assert run(path, "credit")[1] == "C0001\tAda\t2.00 USD\nC0002\tBen\t6.50 EUR\n"
    assert load_state(path).customers.get("C0002").credit == 650


def test_credit_errors_do_not_save(tmp_path):
    path = tmp_path / "shop.json"
    seed(path)
    before = path.read_text()
    for args in [
        ("grant-credit", "C9999", "5"),
        ("grant-credit", "C0001", "abc"),
        ("grant-credit", "C0001", "0"),
        ("grant-credit", "C0001", "-2"),
        ("grant-credit", "C0001", "1.234"),
        ("credit", "C9999"),
    ]:
        code, out, err = run(path, *args)
        assert code == 1 and out == "" and err.startswith("error:"), args
    assert path.read_text() == before


def test_report_and_invoice_show_returns_and_credit(tmp_path):
    path = tmp_path / "shop.json"
    seed(path)
    run(path, "return", "O0001", "TEA=1")
    run(path, "grant-credit", "C0001", "5")
    report = run(path, "report")[1]
    assert report.splitlines()[-3:] == ["Returns: 2.47", "Net revenue: 19.64", "Store credit: 5.00"]
    text = run(path, "invoice", "O0001")[1]
    assert text.splitlines()[-2:] == ["Return R0001: 2.22 EUR", "Net total: 13.22 EUR"]
    data = json.loads(run(path, "invoice", "O0001", "--json")[1])
    assert data["returns"] == [{"id": "R0001", "amount": 222, "refund_to": "gateway"}]
    assert data["net_total"] == 1322
    assert json.loads(run(path, "invoice", "O0002", "--json")[1])["returns"] == []
