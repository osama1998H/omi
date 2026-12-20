Add due dates, tags, filtering and JSON persistence.

All types are in the `Tracker` namespace (`src/Tracker/`). Keep these exact names and signatures; other code compiles against them. Everything else in the public API stays as it is. Use only the base class library (`System.Text.Json` for JSON).

- `TaskStore.Add(string title, DateOnly? due = null, IEnumerable<string>? tags = null)` returns `TodoTask`. Duplicate tags are dropped and the first-seen order is kept.
- `TodoTask` has a `DateOnly? Due` property (default `null`) and an `IReadOnlyList<string> Tags` property (default empty, never `null`).
- `TaskStore.List(bool overdue = false, DateOnly? today = null, string? tag = null)` returns `IReadOnlyList<TodoTask>`:
  - With `overdue: true`, only tasks that are not done and have `Due` earlier than `today` are returned. `overdue: true` without `today` throws `ArgumentException`.
  - With `tag: "x"`, only tasks carrying tag `x` are returned.
  - The filters combine. Results stay in id order.
- `void TaskStore.Save(string path)` writes the store to a JSON file. `static TaskStore TaskStore.Load(string path)` returns a store with the same tasks (ids, titles, done, due, tags). Adding a task after loading gets the next id after the highest loaded id.
