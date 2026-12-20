Add due dates, tags, filtering and JSON persistence.

Dates:
- Add `pub struct Date { pub year: i32, pub month: u32, pub day: u32 }`, exported from the crate root (`tracker::Date`), with `pub fn new(year: i32, month: u32, day: u32) -> Date`. It derives at least `Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord`, so dates compare chronologically. Calendar validation is not required.

Tasks:
- Every `Task` has `pub due: Option<Date>` and `pub tags: Vec<String>`. `TaskStore::add(&mut self, title: &str)` keeps its signature and gives `due: None` and no tags.
- New: `TaskStore::add_with(&mut self, title: &str, due: Option<Date>, tags: &[&str]) -> Result<Task, TrackerError>`, with the same title rules as `add`. Duplicate tags are dropped and the first-seen order is kept.

Filtering:
- Add `pub struct ListFilter { pub overdue: bool, pub today: Option<Date>, pub tag: Option<String> }`, exported from the crate root, deriving at least `Debug, Clone, Default`.
- New: `TaskStore::list_filtered(&self, filter: &ListFilter) -> Result<Vec<Task>, TrackerError>`:
  - With `overdue: true`, only tasks that are not done and have a `due` earlier than `today` are returned. `overdue: true` with `today: None` returns `Err(TrackerError::MissingToday)`.
  - With `tag: Some(x)`, only tasks carrying tag `x` are returned.
  - The filters combine. Results stay in id order. `ListFilter::default()` returns every task. `list()` is unchanged.

Persistence:
- New: `TaskStore::save(&self, path: impl AsRef<std::path::Path>) -> Result<(), TrackerError>` writes the store to a JSON file. The JSON layout is up to you.
- New: `TaskStore::load(path: impl AsRef<std::path::Path>) -> Result<TaskStore, TrackerError>` returns a store with the same tasks (ids, titles, done, due, tags). Adding a task after loading gets the next id after the highest loaded id.
- I/O and JSON failures return `Err(TrackerError::Persistence(message))`, where `message` is a `String`.

Errors and dependencies:
- Add the variants `MissingToday` and `Persistence(String)` to `TrackerError`. Keep `Task` and `TrackerError` deriving `Debug, Clone, PartialEq, Eq`.
- You may add `serde` (with the `derive` feature) and `serde_json` to `[dependencies]`. Add no other dependencies.
