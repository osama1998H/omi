Add task priorities to the store.

- `TaskStore.add(title, options?: { priority?: "low" | "normal" | "high" })`. The default is `"normal"`. Any other value throws an `Error`.
- Every `Task` has a `priority` field.
- `TaskStore.list(options?: { sortByPriority?: boolean })`. With `sortByPriority: true`, the result is ordered high, then normal, then low; tasks with equal priority stay in id order. The default behaviour is unchanged.
