Add due dates, tags, filtering, JSON persistence and tag UI.

Store:
- `TaskStore.add(title, options?: { dueDate?: string; tags?: string[] })`. `dueDate` is `YYYY-MM-DD`; an invalid date string throws an `Error`. Duplicate tags are dropped and the first-seen order is kept.
- Every `Task` has `dueDate` (`string | null`) and `tags` (`string[]`).
- `TaskStore.list(options?: { overdue?: boolean; today?: string; tag?: string })`:
  - With `overdue: true`, only tasks that are not done and have `dueDate` earlier than `today` are returned. `overdue: true` without `today` throws.
  - With `tag`, only tasks carrying that tag are returned.
  - The filters combine. Results stay in id order.
- `toJSON(): string` serialises the store. `static fromJSON(json: string): TaskStore` restores it. Adding after restoring gets the next id after the highest restored id.

UI:
- Each task `<li>` shows one `<span class="tag">` per tag, with the tag as its text.
- `index.html` has an `<input id="tag-filter">`. Typing in it (the `input` event) shows only the tasks carrying exactly that tag; an empty value shows all tasks.
