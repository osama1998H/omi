Add undo/redo and CSV import/export.

Undo/redo:
- New: `TaskStore::undo(&mut self) -> bool` reverts the most recent `add` or `complete` and returns `true`. With nothing to undo, it returns `false`.
- New: `TaskStore::redo(&mut self) -> bool` re-applies the most recently undone operation and returns `true`, or returns `false` when there is nothing to redo.
- Any new successful `add` or `complete` clears the redo history. Undoing an `add` removes that task. Redoing it restores the task with the same id.

CSV:
- New: `TaskStore::export_csv(&self, path: impl AsRef<std::path::Path>) -> Result<(), TrackerError>` writes a CSV file with the header `id,title,done` and one row per task in id order. `done` is written as `true` or `false`. Use standard CSV quoting: a field that contains a comma, a double quote or a line break is wrapped in double quotes, and each double quote inside it is doubled.
- New: `TaskStore::import_csv(path: impl AsRef<std::path::Path>) -> Result<(TaskStore, Vec<(usize, String)>), TrackerError>` returns `Ok((store, errors))`:
  - Valid rows are imported with their ids and done state. Adding after the import gets the next id after the highest imported id.
  - `errors` holds one `(line_number, message)` pair per invalid row, in file order, with a non-empty `message`. Line 1 is the header, so the first data row is line 2.
  - A row is invalid, and is skipped, when its id is not a positive integer, its id duplicates an earlier row, its title is blank, or `done` is not `true` or `false` (case-insensitive).
  - Titles may contain commas and quotes, using standard CSV quoting.
- I/O failures in `export_csv` and `import_csv` return `Err(TrackerError::Persistence(message))`, where `message` is a `String`.

Errors and dependencies:
- Add the variant `Persistence(String)` to `TrackerError`. Keep `Task` and `TrackerError` deriving `Debug, Clone, PartialEq, Eq`.
- Use the standard library only. Do not add dependencies.
