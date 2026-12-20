Add task priorities.

- Add `pub enum Priority { Low, Normal, High }`, exported from the crate root (`tracker::Priority`), deriving at least `Debug, Clone, Copy, PartialEq, Eq`.
- `Priority` implements `std::str::FromStr` with `type Err = TrackerError`. Exactly `"low"`, `"normal"` and `"high"` parse (case-sensitive). Any other string returns `Err(TrackerError::InvalidPriority(s))`, where `s` is the rejected input as a `String`. Add the `InvalidPriority(String)` variant to `TrackerError`.
- Every `Task` has a `pub priority: Priority` field.
- `TaskStore::add(&mut self, title: &str)` keeps its signature and gives the task `Priority::Normal`.
- New: `TaskStore::add_with_priority(&mut self, title: &str, priority: Priority) -> Result<Task, TrackerError>`, with the same title rules as `add`.
- New: `TaskStore::list_by_priority(&self) -> Vec<Task>`. The result is ordered high, then normal, then low; tasks with equal priority stay in id order. `list()` is unchanged.
- Keep `Task` and `TrackerError` deriving `Debug, Clone, PartialEq, Eq`. Do not add dependencies.
