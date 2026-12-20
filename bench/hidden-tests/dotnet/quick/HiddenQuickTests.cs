using Tracker;

namespace Tracker.HiddenTests;

public class HiddenQuickTests
{
    [Theory]
    [InlineData("")]
    [InlineData("   ")]
    [InlineData("\t\n")]
    public void BlankTitleMessage(string title)
    {
        var error = Assert.ThrowsAny<ArgumentException>(() => new TaskStore().Add(title));
        Assert.Equal("Title cannot be empty", error.Message);
    }

    [Fact]
    public void ValidTitleStillWorks()
    {
        Assert.Equal("ok", new TaskStore().Add("ok").Title);
    }
}
