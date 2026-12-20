import threading

import pytest

from tracker import InMemoryStorage, JsonFileStorage, TaskStore


def chain():
    store = TaskStore()
    store.add("design")
    store.add("build", depends_on=[1])
    store.add("docs")
    store.add("ship", depends_on=[2, 3])
    return store


def test_depends_on_sorted_and_validated():
    store = chain()
    assert store.get(4).depends_on == [2, 3]
    with pytest.raises(KeyError):
        store.add("x", depends_on=[99])


def test_cycle_rejected_and_store_unchanged():
    store = chain()
    with pytest.raises(ValueError):
        store.add_dependency(1, 4)
    with pytest.raises(ValueError):
        store.add_dependency(2, 2)
    assert store.get(1).depends_on == []
    with pytest.raises(KeyError):
        store.add_dependency(1, 42)


def test_complete_requires_dependencies():
    store = chain()
    with pytest.raises(ValueError):
        store.complete(2)
    store.complete(1)
    store.complete(2)
    assert store.get(2).done


def test_next_actionable():
    store = chain()
    assert [t.id for t in store.next_actionable()] == [1, 3]
    store.complete(1)
    assert [t.id for t in store.next_actionable()] == [2, 3]
    store.complete(2)
    store.complete(3)
    assert [t.id for t in store.next_actionable()] == [4]


def test_topological_order_prefers_lower_ids():
    store = TaskStore()
    store.add("a")
    store.add("b")
    store.add("c")
    store.add_dependency(1, 3)
    assert [t.id for t in store.topological_order()] == [2, 3, 1]


def test_in_memory_storage_receives_saves():
    storage = InMemoryStorage()
    store = TaskStore(storage=storage)
    store.add("a")
    store.add("b", depends_on=[1])
    store.complete(1)
    assert len(storage.load()) == 2
    reopened = TaskStore(storage=storage)
    assert [(t.id, t.done, t.depends_on) for t in reopened.list()] == [(1, True, []), (2, False, [1])]


def test_json_file_storage_persists(tmp_path):
    path = tmp_path / "tasks.json"
    store = TaskStore(storage=JsonFileStorage(path))
    store.add("a")
    store.add("b", depends_on=[1])
    store.complete(1)
    reopened = TaskStore(storage=JsonFileStorage(path))
    assert [(t.id, t.title, t.done, t.depends_on) for t in reopened.list()] == [(1, "a", True, []), (2, "b", False, [1])]
    assert reopened.add("c").id == 3


def test_concurrent_adds_are_safe():
    store = TaskStore()
    def worker():
        for _ in range(200):
            store.add("t")
    threads = [threading.Thread(target=worker) for _ in range(8)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    ids = [t.id for t in store.list()]
    assert len(ids) == 1600
    assert sorted(set(ids)) == list(range(1, 1601))
