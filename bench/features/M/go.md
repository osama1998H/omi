Add due dates, tags, filtering and JSON persistence.

Use only the Go standard library (`time`, `encoding/json`, `os`). Keep every existing signature (`NewTaskStore`, `Add`, `Get`, `List`, `Complete`) unchanged.

- `Task` has two new fields: `Due time.Time` and `Tags []string`. A zero `Due` (`Due.IsZero()`) means the task has no due date. `Add(title)` creates a task with a zero `Due` and no tags.
- Define `type AddOptions struct { Due time.Time; Tags []string }` and the method `func (s *TaskStore) AddWithOptions(title string, opts AddOptions) (Task, error)`. Duplicate tags are dropped and the first-seen order is kept. Blank titles are still rejected as they are by `Add`.
- Due dates are calendar dates: only the year, month and day of `Due` and `Today` matter.
- Define `type ListOptions struct { Overdue bool; Today time.Time; Tag string }` and the method `func (s *TaskStore) ListFiltered(opts ListOptions) ([]Task, error)`:
  - With `Overdue: true`, only tasks that are not done and have a non-zero `Due` earlier than `Today` are returned. `Overdue: true` with a zero `Today` returns an error for which `errors.Is(err, ErrTodayRequired)` is true. Define `var ErrTodayRequired`.
  - With a non-empty `Tag`, only tasks carrying exactly that tag are returned.
  - The filters combine. Results are in id order. Zero-value `ListOptions` returns every task.
- `func (s *TaskStore) Save(path string) error` writes the store to a JSON file.
- The package-level function `func Load(path string) (*TaskStore, error)` returns a store with the same tasks (ids, titles, done, due dates, tags). Adding a task after loading gets the next id after the highest loaded id.
