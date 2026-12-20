Add task priorities.

- `TaskStore.add(title, priority="normal")`. Allowed priorities: `"low"`, `"normal"`, `"high"`. Any other value raises `ValueError`.
- Every `Task` has a `priority` attribute.
- `TaskStore.list(sort_by_priority=False)`. When `sort_by_priority=True`, the result is ordered high, then normal, then low; tasks with equal priority stay in id order. The default behaviour is unchanged.
