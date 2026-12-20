Add task dependencies, pluggable storage, and blocked-task UI.

Dependencies (`src/store.ts`):
- `add(title, options?: { dependsOn?: number[] })`. An unknown id throws.
- `addDependency(taskId: number, dependsOnId: number): void`. Unknown ids throw. An edge that would create a cycle, including a self-dependency, throws, and the store is left unchanged.
- `Task` has `dependsOn: number[]`, sorted ascending.
- `complete(id)` throws if any dependency is not done.
- `nextActionable(): Task[]` returns the tasks that are not done and whose dependencies are all done, in id order.
- `topologicalOrder(): Task[]` returns every task so that each task comes after all of its dependencies. Among tasks that are ready at the same time, the lower id comes first.

Storage (`src/store.ts` exports):
- `interface TaskStorage { load(): TaskData[]; save(tasks: TaskData[]): void }`, where `TaskData` holds `id`, `title`, `done` and `dependsOn`.
- `class MemoryStorage implements TaskStorage`.
- `class LocalStorageAdapter implements TaskStorage`, with constructor `(storage: Storage, key: string)`, storing JSON under `key`.
- `new TaskStore(storage?: TaskStorage)` loads from storage when given, and saves the full list after every successful mutation. A new store on the same storage sees the same tasks and continues the id sequence.

UI:
- A task whose dependencies are not all done renders its `<li>` with the class `blocked`.
- Clicking a blocked task does nothing: it stays not done, and no error is thrown.
