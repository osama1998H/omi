Add task dependencies, pluggable storage, and thread safety.

Dependencies:
- `TaskStore.add(title, depends_on=())` takes ids of existing tasks. An unknown id raises `KeyError`.
- `TaskStore.add_dependency(task_id, depends_on_id)` adds an edge. Unknown ids raise `KeyError`. An edge that would create a cycle, including a self-dependency, raises `ValueError`, and the store is left unchanged.
- `Task` has a `depends_on` attribute: a sorted list of ids.
- `TaskStore.complete(task_id)` raises `ValueError` if any dependency is not done.
- `TaskStore.next_actionable()` returns the tasks that are not done and whose dependencies are all done, in id order.
- `TaskStore.topological_order()` returns every task so that each task comes after all of its dependencies. Among tasks that are ready at the same time, the lower id comes first.

Storage:
- `tracker.storage` defines `InMemoryStorage()` and `JsonFileStorage(path)`, both exported from `tracker`. Each has `load() -> list[dict]` and `save(tasks: list[dict]) -> None`.
- `TaskStore(storage=None)` loads its tasks from `storage` when one is given. It saves the full task list through `storage.save` after every successful mutation (`add`, `complete`, `add_dependency`). A new store on the same `JsonFileStorage` path sees the same tasks, including done state and dependencies, and continues the id sequence.

Concurrency:
- `TaskStore` is safe to use from several threads. Concurrent `add` calls never produce duplicate ids or lost tasks.
