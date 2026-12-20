Add undo/redo and CSV import/export.

All types are in the `Tracker` namespace (`src/Tracker/`). Keep these exact names and signatures; other code compiles against them. Everything else in the public API stays as it is. Use only the base class library (no CSV packages).

- `bool TaskStore.Undo()` reverts the most recent `Add` or `Complete` and returns `true`. With nothing to undo, it returns `false`. `bool TaskStore.Redo()` re-applies the most recently undone operation and returns `true`, or returns `false` when there is nothing to redo. Any new `Add` or `Complete` clears the redo history. Undoing an `Add` removes that task. Redoing it restores the task with the same id.
- `void TaskStore.ExportCsv(string path)` writes a CSV file with the header `id,title,done` and one row per task in id order. `done` is written as `true` or `false`. Fields use standard CSV (RFC 4180) quoting: a field containing a comma, a double quote or a line break is wrapped in double quotes, and double quotes inside it are doubled.
- `public sealed record CsvError(int Line, string Message);`
- `static (TaskStore Store, IReadOnlyList<CsvError> Errors) TaskStore.ImportCsv(string path)`:
  - Valid rows are imported with their ids and done state. Adding after the import gets the next id after the highest imported id.
  - `Errors` holds one `CsvError` per invalid row, in file order, each with a non-empty `Message`. Line 1 is the header, so the first data row is line 2.
  - A row is invalid, and is skipped, when it does not have exactly three fields, its id is not a positive integer, its id duplicates an earlier row, its title is blank, or `done` is not `true` or `false` (case-insensitive).
  - Titles may contain commas and quotes, using standard CSV quoting.
