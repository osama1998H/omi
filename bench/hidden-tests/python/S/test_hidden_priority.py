import pytest

from tracker import TaskStore


def test_default_priority_is_normal():
    assert TaskStore().add("a").priority == "normal"


@pytest.mark.parametrize("priority", ["low", "normal", "high"])
def test_allowed_priorities(priority):
    assert TaskStore().add("a", priority=priority).priority == priority


@pytest.mark.parametrize("priority", ["urgent", "", "HIGH", None])
def test_invalid_priority_raises(priority):
    with pytest.raises(ValueError):
        TaskStore().add("a", priority=priority)


def test_sort_by_priority_is_stable():
    store = TaskStore()
    store.add("l1", priority="low")
    store.add("h1", priority="high")
    store.add("n1")
    store.add("h2", priority="high")
    store.add("l2", priority="low")
    titles = [task.title for task in store.list(sort_by_priority=True)]
    assert titles == ["h1", "h2", "n1", "l1", "l2"]


def test_default_list_order_unchanged():
    store = TaskStore()
    store.add("a", priority="low")
    store.add("b", priority="high")
    assert [task.title for task in store.list()] == ["a", "b"]
