using Tracker;

namespace Tracker.HiddenTests;

public class HiddenSTests
{
    [Fact]
    public void DefaultPriorityIsNormal()
    {
        Assert.Equal("normal", new TaskStore().Add("a").Priority);
    }

    [Theory]
    [InlineData("low")]
    [InlineData("normal")]
    [InlineData("high")]
    public void AllowedPriorities(string priority)
    {
        Assert.Equal(priority, new TaskStore().Add("a", priority: priority).Priority);
    }

    [Theory]
    [InlineData("urgent")]
    [InlineData("")]
    [InlineData("HIGH")]
    [InlineData(null)]
    public void InvalidPriorityThrows(string? priority)
    {
        Assert.ThrowsAny<ArgumentException>(() => new TaskStore().Add("a", priority: priority!));
    }

    [Fact]
    public void SortByPriorityIsStable()
    {
        var store = new TaskStore();
        store.Add("l1", priority: "low");
        store.Add("h1", priority: "high");
        store.Add("n1");
        store.Add("h2", priority: "high");
        store.Add("l2", priority: "low");
        var titles = store.List(sortByPriority: true).Select(task => task.Title).ToArray();
        Assert.Equal(new[] { "h1", "h2", "n1", "l1", "l2" }, titles);
    }

    [Fact]
    public void DefaultListOrderUnchanged()
    {
        var store = new TaskStore();
        store.Add("a", priority: "low");
        store.Add("b", priority: "high");
        Assert.Equal(new[] { "a", "b" }, store.List().Select(task => task.Title).ToArray());
    }
}
