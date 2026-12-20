namespace Tracker;

public sealed class TaskStore
{
    private readonly Dictionary<int, TodoTask> _tasks = new();
    private int _nextId = 1;

    public TodoTask Add(string title)
    {
        if (string.IsNullOrWhiteSpace(title))
        {
            throw new ArgumentException("empty title");
        }

        var task = new TodoTask(_nextId, title.Trim(), false);
        _tasks[task.Id] = task;
        _nextId++;
        return task;
    }

    public TodoTask Get(int id)
    {
        if (!_tasks.TryGetValue(id, out var task))
        {
            throw new KeyNotFoundException($"task {id} not found");
        }

        return task;
    }

    public IReadOnlyList<TodoTask> List()
    {
        return _tasks.Values.OrderBy(task => task.Id).ToList();
    }

    public TodoTask Complete(int id)
    {
        var task = Get(id) with { Done = true };
        _tasks[id] = task;
        return task;
    }
}
