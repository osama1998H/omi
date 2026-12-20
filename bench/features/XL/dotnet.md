Add task dependencies, pluggable storage, and thread safety.

All types are in the `Tracker` namespace (`src/Tracker/`). Keep these exact names and signatures; other code compiles against them. Everything else in the public API stays as it is. Use only the base class library (`System.Text.Json` for JSON).

Dependencies:
- `TaskStore.Add(string title, IEnumerable<int>? dependsOn = null)` returns `TodoTask`. The ids must be of existing tasks; an unknown id throws `KeyNotFoundException`.
- `void TaskStore.AddDependency(int taskId, int dependsOnId)` adds an edge: `taskId` depends on `dependsOnId`. Unknown ids throw `KeyNotFoundException`. An edge that would create a cycle, including a self-dependency, throws `InvalidOperationException`, and the store is left unchanged.
- `TodoTask` has an `IReadOnlyList<int> DependsOn` property: the ids it depends on, sorted ascending (empty, never `null`, when there are none).
- `TaskStore.Complete(int id)` throws `InvalidOperationException` if any dependency is not done.
- `IReadOnlyList<TodoTask> TaskStore.NextActionable()` returns the tasks that are not done and whose dependencies are all done, in id order.
- `IReadOnlyList<TodoTask> TaskStore.TopologicalOrder()` returns every task so that each task comes after all of its dependencies. Among tasks that are ready at the same time, the lower id comes first.

Storage:
- `public sealed record TaskData(int Id, string Title, bool Done, IReadOnlyList<int> DependsOn);`
- `public interface ITaskStorage { IReadOnlyList<TaskData> Load(); void Save(IReadOnlyList<TaskData> tasks); }`
- `public sealed class MemoryTaskStorage : ITaskStorage`, with a parameterless constructor. It starts empty and keeps whatever was last saved.
- `public sealed class JsonFileTaskStorage : ITaskStorage`, with constructor `JsonFileTaskStorage(string path)`. It stores the tasks as JSON in `path`. `Load()` returns an empty list when the file does not exist.
- `public TaskStore(ITaskStorage? storage = null)`. The store loads its tasks from `storage` when one is given. It saves the full task list through `storage.Save` after every successful mutation (`Add`, `Complete`, `AddDependency`). A new store on the same storage (or on a new `JsonFileTaskStorage` with the same path) sees the same tasks, including done state and dependencies, and continues the id sequence.

Concurrency:
- `TaskStore` is safe to use from several threads. Concurrent `Add` calls never produce duplicate ids or lost tasks.
