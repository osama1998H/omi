using Tracker;

namespace Tracker.HiddenTests;

public class HiddenMTests
{
    private static readonly DateOnly Today = new(2026, 6, 15);

    private static TaskStore MakeStore()
    {
        var store = new TaskStore();
        store.Add("past", due: new DateOnly(2026, 6, 1), tags: new[] { "work", "urgent", "work" });
        store.Add("future", due: new DateOnly(2026, 7, 1), tags: new[] { "work" });
        store.Add("nodue", tags: new[] { "home" });
        var done = store.Add("past-done", due: new DateOnly(2026, 5, 1), tags: new[] { "work" });
        store.Complete(done.Id);
        return store;
    }

    private static string Describe(TodoTask task)
    {
        return $"{task.Id}|{task.Title}|{task.Done}|{task.Due?.ToString("yyyy-MM-dd")}|{string.Join(",", task.Tags)}";
    }

    [Fact]
    public void Defaults()
    {
        var task = new TaskStore().Add("x");
        Assert.Null(task.Due);
        Assert.NotNull(task.Tags);
        Assert.Empty(task.Tags);
    }

    [Fact]
    public void TagsDeduplicatedInOrder()
    {
        Assert.Equal(new[] { "work", "urgent" }, MakeStore().Get(1).Tags.ToArray());
    }

    [Fact]
    public void OverdueFilter()
    {
        var titles = MakeStore().List(overdue: true, today: Today).Select(task => task.Title).ToArray();
        Assert.Equal(new[] { "past" }, titles);
    }

    [Fact]
    public void OverdueRequiresToday()
    {
        Assert.ThrowsAny<ArgumentException>(() => MakeStore().List(overdue: true));
    }

    [Fact]
    public void TagFilter()
    {
        var titles = MakeStore().List(tag: "work").Select(task => task.Title).ToArray();
        Assert.Equal(new[] { "past", "future", "past-done" }, titles);
    }

    [Fact]
    public void FiltersCombine()
    {
        Assert.Empty(MakeStore().List(overdue: true, today: Today, tag: "home"));
    }

    [Fact]
    public void SaveAndLoadRoundtrip()
    {
        var directory = Directory.CreateTempSubdirectory();
        try
        {
            var path = Path.Combine(directory.FullName, "tasks.json");
            var original = MakeStore();
            original.Save(path);
            var loaded = TaskStore.Load(path);
            Assert.Equal(original.List().Select(Describe).ToArray(), loaded.List().Select(Describe).ToArray());
            Assert.Equal(5, loaded.Add("next").Id);
        }
        finally
        {
            directory.Delete(true);
        }
    }
}
