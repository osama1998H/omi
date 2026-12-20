Add undo/redo and CSV import/export.

- `TaskStore.undo()` reverts the most recent `add` or `complete` and returns `True`. With nothing to undo, it returns `False`. `TaskStore.redo()` re-applies the most recently undone operation and returns `True`, or returns `False` when there is nothing to redo. Any new `add` or `complete` clears the redo history. Undoing an `add` removes that task. Redoing it restores the task with the same id.
- `TaskStore.export_csv(path)` writes a CSV file with the header `id,title,done` and one row per task in id order. `done` is written as `true` or `false`.
- `TaskStore.import_csv(path)` is a classmethod that returns a tuple `(store, errors)`:
  - Valid rows are imported with their ids and done state. Adding after the import gets the next id after the highest imported id.
  - `errors` is a list of `(line_number, message)` tuples. Line 1 is the header, so the first data row is line 2.
  - A row is invalid, and is skipped, when its id is not a positive integer, its id duplicates an earlier row, its title is blank, or `done` is not `true` or `false` (case-insensitive).
  - Titles may contain commas and quotes, using standard CSV quoting.
