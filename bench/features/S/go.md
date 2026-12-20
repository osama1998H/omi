Add task priorities.

Use only the Go standard library. Keep every existing signature (`NewTaskStore`, `Add`, `Get`, `List`, `Complete`) unchanged.

- Define `type Priority string` with the constants `PriorityLow = "low"`, `PriorityNormal = "normal"` and `PriorityHigh = "high"`.
- `Task` has a `Priority Priority` field.
- `Add(title)` creates a task with priority `PriorityNormal`.
- New method `func (s *TaskStore) AddWithPriority(title string, priority Priority) (Task, error)`. Only the three values above are allowed; they are case-sensitive. Any other value, including the empty string, returns an error for which `errors.Is(err, ErrInvalidPriority)` is true. Define `var ErrInvalidPriority`. Blank titles are still rejected as they are by `Add`.
- New method `func (s *TaskStore) ListByPriority() []Task` returns all tasks ordered high, then normal, then low. Tasks with equal priority stay in id order. `List()` is unchanged.
