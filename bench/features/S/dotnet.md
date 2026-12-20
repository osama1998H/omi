Add task priorities.

All types are in the `Tracker` namespace (`src/Tracker/`). Keep these exact names and signatures; other code compiles against them. Everything else in the public API stays as it is.

- `TaskStore.Add(string title, string priority = "normal")` returns `TodoTask`. Allowed priorities are `"low"`, `"normal"` and `"high"` (case-sensitive). Any other value, including `null`, throws `ArgumentException` (a subclass such as `ArgumentNullException` is fine).
- `TodoTask` has a `string Priority` property.
- `TaskStore.List(bool sortByPriority = false)` returns `IReadOnlyList<TodoTask>`. When `sortByPriority` is `true`, the result is ordered high, then normal, then low; tasks with equal priority stay in id order. `List()` with no argument behaves as before (id order).
