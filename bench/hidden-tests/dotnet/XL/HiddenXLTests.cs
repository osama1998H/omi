using System.Collections.Concurrent;
using Tracker;

namespace Tracker.HiddenTests;

public class HiddenXLTests
{
    private static TaskStore Chain()
    {
        var store = new TaskStore();
        store.Add("design");
        store.Add("build", dependsOn: new[] { 1 });
        store.Add("docs");
        store.Add("ship", dependsOn: new[] { 2, 3 });
        return store;
    }

    private static int[] Ids(IEnumerable<TodoTask> tasks)
    {
        return tasks.Select(t => t.Id).ToArray();
    }

    [Fact]
    public void DependsOnSortedAndValidated()
    {
        var store = new TaskStore();
        store.Add("a");
        store.Add("b");
        store.Add("c");
        store.Add("d", dependsOn: new[] { 3, 1, 2 });
        Assert.Equal(new[] { 1, 2, 3 }, store.Get(4).DependsOn.ToArray());
        Assert.Equal(new[] { 2, 3 }, Chain().Get(4).DependsOn.ToArray());
        Assert.Throws<KeyNotFoundException>(() => Chain().Add("x", dependsOn: new[] { 99 }));
    }

    [Fact]
    public void CycleRejectedAndStoreUnchanged()
    {
        var store = Chain();
        Assert.ThrowsAny<InvalidOperationException>(() => store.AddDependency(1, 4));
        Assert.ThrowsAny<InvalidOperationException>(() => store.AddDependency(2, 2));
        Assert.Empty(store.Get(1).DependsOn);
        Assert.Equal(new[] { 1 }, store.Get(2).DependsOn.ToArray());
        Assert.Equal(new[] { 1, 2, 3, 4 }, Ids(store.TopologicalOrder()));
        Assert.Throws<KeyNotFoundException>(() => store.AddDependency(1, 42));
    }

    [Fact]
    public void CompleteRequiresDependencies()
    {
        var store = Chain();
        Assert.ThrowsAny<InvalidOperationException>(() => store.Complete(2));
        Assert.False(store.Get(2).Done);
        store.Complete(1);
        store.Complete(2);
        Assert.True(store.Get(2).Done);
    }

    [Fact]
    public void NextActionable()
    {
        var store = Chain();
        Assert.Equal(new[] { 1, 3 }, Ids(store.NextActionable()));
        store.Complete(1);
        Assert.Equal(new[] { 2, 3 }, Ids(store.NextActionable()));
        store.Complete(2);
        store.Complete(3);
        Assert.Equal(new[] { 4 }, Ids(store.NextActionable()));
    }

    [Fact]
    public void TopologicalOrderPrefersLowerIds()
    {
        var store = new TaskStore();
        store.Add("a");
        store.Add("b");
        store.Add("c");
        store.AddDependency(1, 3);
        Assert.Equal(new[] { 2, 3, 1 }, Ids(store.TopologicalOrder()));
    }

    [Fact]
    public void MemoryStorageReceivesSaves()
    {
        var storage = new MemoryTaskStorage();
        var store = new TaskStore(storage);
        store.Add("a");
        store.Add("b", dependsOn: new[] { 1 });
        store.Complete(1);
        Assert.Equal(2, storage.Load().Count);
        var reopened = new TaskStore(storage);
        var described = reopened.List().Select(t => $"{t.Id}|{t.Done}|{string.Join(",", t.DependsOn)}").ToArray();
        Assert.Equal(new[] { "1|True|", "2|False|1" }, described);
    }

    [Fact]
    public void JsonFileStoragePersists()
    {
        var directory = Directory.CreateTempSubdirectory();
        try
        {
            var path = Path.Combine(directory.FullName, "tasks.json");
            var store = new TaskStore(new JsonFileTaskStorage(path));
            store.Add("a");
            store.Add("b", dependsOn: new[] { 1 });
            store.Complete(1);
            var reopened = new TaskStore(new JsonFileTaskStorage(path));
            var described = reopened.List().Select(t => $"{t.Id}|{t.Title}|{t.Done}|{string.Join(",", t.DependsOn)}").ToArray();
            Assert.Equal(new[] { "1|a|True|", "2|b|False|1" }, described);
            Assert.Equal(3, reopened.Add("c").Id);
        }
        finally
        {
            directory.Delete(true);
        }
    }

    [Fact]
    public void ConcurrentAddsAreSafe()
    {
        var store = new TaskStore();
        var failures = new ConcurrentQueue<Exception>();
        var threads = Enumerable.Range(0, 8).Select(_ => new Thread(() =>
        {
            try
            {
                for (var i = 0; i < 200; i++)
                {
                    store.Add("t");
                }
            }
            catch (Exception error)
            {
                failures.Enqueue(error);
            }
        })).ToList();
        threads.ForEach(thread => thread.Start());
        threads.ForEach(thread => thread.Join());
        Assert.Empty(failures);
        var ids = Ids(store.List());
        Assert.Equal(1600, ids.Length);
        Assert.Equal(Enumerable.Range(1, 1600).ToArray(), ids.OrderBy(id => id).ToArray());
    }
}
