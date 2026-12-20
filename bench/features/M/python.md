Add due dates, tags, filtering and JSON persistence.

- `TaskStore.add(title, due=None, tags=())`. `due` is a `datetime.date` or `None`. `tags` is any iterable of strings; duplicates are dropped and the first-seen order is kept.
- Every `Task` has `due` and `tags` attributes. `tags` is a list of strings.
- `TaskStore.list(overdue=False, today=None, tag=None)`:
  - With `overdue=True`, only tasks that are not done and have `due` earlier than `today` are returned. `overdue=True` without `today` raises `ValueError`.
  - With `tag="x"`, only tasks carrying tag `x` are returned.
  - The filters combine. Results stay in id order.
- `TaskStore.save(path)` writes the store to a JSON file. `TaskStore.load(path)` is a classmethod that returns a store with the same tasks (ids, titles, done, due, tags). Adding a task after loading gets the next id after the highest loaded id.
