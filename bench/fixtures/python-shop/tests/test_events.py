from shop.events import EventBus


def test_publish_reaches_named_and_wildcard_handlers():
    bus = EventBus()
    seen = []
    bus.subscribe("order.placed", lambda e: seen.append(("named", e.payload["order_id"])))
    bus.subscribe("*", lambda e: seen.append(("any", e.name)))
    bus.publish("order.placed", order_id="O0001")
    bus.publish("order.shipped", order_id="O0001")
    assert seen == [("named", "O0001"), ("any", "order.placed"), ("any", "order.shipped")]


def test_unsubscribe_and_history():
    bus = EventBus()
    seen = []
    unsubscribe = bus.subscribe("x", seen.append)
    bus.publish("x", n=1)
    unsubscribe()
    bus.publish("x", n=2)
    assert [e.payload["n"] for e in seen] == [1]
    assert [e.seq for e in bus.history("x")] == [1, 2]


def test_handler_errors_are_collected():
    bus = EventBus()

    def boom(event):
        raise RuntimeError("boom")

    bus.subscribe("x", boom)
    event = bus.publish("x")
    assert len(bus.errors) == 1
    assert bus.errors[0][0] is event
