Add undo/redo, CSV import/export, and an Undo button.

Store (`src/store.ts`):
- `undo(): boolean` reverts the most recent `add` or `complete`. `redo(): boolean` re-applies the most recently undone operation. Both return `false` when there is nothing to do. Any new `add` or `complete` clears the redo history. Undoing an `add` removes that task. Redoing it restores the task with the same id.
- `toCSV(): string` returns a CSV with the header `id,title,done` and one row per task in id order. `done` is `true` or `false`.
- `static fromCSV(csv: string): { store: TaskStore; errors: { line: number; message: string }[] }`:
  - Valid rows are imported with their ids and done state. Adding afterwards gets the next id after the highest imported id.
  - Line 1 is the header, so the first data row is line 2.
  - A row is invalid, and is skipped with an error, when its id is not a positive integer, its id duplicates an earlier row, its title is blank, or `done` is not `true` or `false` (case-insensitive).
  - Titles may contain commas and quotes, using standard CSV quoting.

UI:
- `index.html` has a `<button id="undo-button" type="button">Undo</button>`.
- Clicking it undoes the last operation and re-renders the list.
- It is `disabled` whenever there is nothing to undo, including on first render.
