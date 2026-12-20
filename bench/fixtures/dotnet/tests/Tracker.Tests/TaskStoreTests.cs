using Tracker;

namespace Tracker.Tests;

public class TaskStoreTests
{
    [Fact]
    public void AddAssignsIncrementingIds()
    {
        var store = new TaskStore();
        Assert.Equal(1, store.Add("a").Id);
        Assert.Equal(2, store.Add("b").Id);
    }

    [Fact]
    public void AddTrimsTitle()
    {
        Assert.Equal("write docs", new TaskStore().Add("  write docs  ").Title);
    }

    [Fact]
    public void AddRejectsBlankTitle()
    {
        Assert.ThrowsAny<ArgumentException>(() => new TaskStore().Add("   "));
    }

    [Fact]
    public void ListOrdersById()
    {
        var store = new TaskStore();
        store.Add("first");
        store.Add("second");
        Assert.Equal(new[] { "first", "second" }, store.List().Select(task => task.Title).ToArray());
    }

    [Fact]
    public void CompleteMarksDone()
    {
        var store = new TaskStore();
        var task = store.Add("x");
        store.Complete(task.Id);
        Assert.True(store.Get(task.Id).Done);
    }

    [Fact]
    public void GetUnknownThrowsKeyNotFound()
    {
        Assert.Throws<KeyNotFoundException>(() => new TaskStore().Get(99));
    }
}
