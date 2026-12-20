Add task dependencies, pluggable storage, and thread safety.

Thread safety:
- `TaskStore` must be `Send + Sync`, and every `TaskStore` method takes `&self`, so one store can be shared across threads as `Arc<TaskStore>`. The existing methods become:
  - `TaskStore::new() -> TaskStore`
  - `add(&self, title: &str) -> Result<Task, TrackerError>`
  - `get(&self, id: u64) -> Result<Task, TrackerError>`
  - `list(&self) -> Vec<Task>`
  - `complete(&self, id: u64) -> Result<Task, TrackerError>`
- Concurrent `add` calls never produce duplicate ids or lost tasks.

Dependencies:
- `Task` has `pub depends_on: Vec<u64>`, sorted ascending. `add(title)` gives an empty list.
- New: `add_with_deps(&self, title: &str, depends_on: &[u64]) -> Result<Task, TrackerError>` takes ids of existing tasks. An unknown id returns `Err(TrackerError::NotFound(id))` and adds nothing.
- New: `add_dependency(&self, task_id: u64, depends_on_id: u64) -> Result<(), TrackerError>` adds an edge. Unknown ids return `Err(TrackerError::NotFound(id))`. An edge that would create a cycle, including a self-dependency, returns `Err(TrackerError::Cycle)`, and the store is left unchanged.
- `complete(&self, id)` returns `Err(TrackerError::Blocked(id))` if any dependency of task `id` is not done; the task stays not done.
- New: `next_actionable(&self) -> Vec<Task>` returns the tasks that are not done and whose dependencies are all done, in id order.
- New: `topological_order(&self) -> Vec<Task>` returns every task so that each task comes after all of its dependencies. Among tasks that are ready at the same time, the lower id comes first.

Storage:
- Add a public module `tracker::storage` that defines:
  - `pub trait Storage: Send + Sync { fn load(&self) -> Result<Vec<Task>, TrackerError>; fn save(&self, tasks: &[Task]) -> Result<(), TrackerError>; }`
  - `pub struct InMemoryStorage`, with `InMemoryStorage::new() -> InMemoryStorage`. It keeps the last saved list; `load` returns it, or an empty list before the first save.
  - `pub struct JsonFileStorage`, with `JsonFileStorage::new(path: impl Into<std::path::PathBuf>) -> JsonFileStorage`. It stores the list as JSON at `path`; `load` returns an empty list when the file does not exist.
- `Storage`, `InMemoryStorage` and `JsonFileStorage` are also exported from the crate root.
- New: `TaskStore::with_storage(storage: std::sync::Arc<dyn Storage>) -> Result<TaskStore, TrackerError>` loads its tasks from `storage`. After every successful mutation (`add`, `add_with_deps`, `complete`, `add_dependency`) the store saves its full task list, in id order, through `storage.save`. A new store on the same storage sees the same tasks, including done state and dependencies, and continues the id sequence.
- I/O and JSON failures return `Err(TrackerError::Persistence(message))`, where `message` is a `String`.

Errors and dependencies:
- Add the variants `Cycle`, `Blocked(u64)` and `Persistence(String)` to `TrackerError`. Keep `Task` and `TrackerError` deriving `Debug, Clone, PartialEq, Eq`.
- You may add `serde` (with the `derive` feature) and `serde_json` to `[dependencies]`. Add no other dependencies.
