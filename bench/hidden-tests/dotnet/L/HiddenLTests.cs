using System.Text;
using Tracker;

namespace Tracker.HiddenTests;

public class HiddenLTests
{
    private static List<List<string>> ReadCsv(string text)
    {
        var rows = new List<List<string>>();
        var row = new List<string>();
        var field = new StringBuilder();
        var quoted = false;
        var index = 0;
        while (index < text.Length)
        {
            var c = text[index];
            if (quoted)
            {
                if (c == '"' && index + 1 < text.Length && text[index + 1] == '"')
                {
                    field.Append('"');
                    index += 2;
                    continue;
                }
                if (c == '"')
                {
                    quoted = false;
                }
                else
                {
                    field.Append(c);
                }
                index++;
                continue;
            }
            if (c == '"')
            {
                quoted = true;
            }
            else if (c == ',')
            {
                row.Add(field.ToString());
                field.Clear();
            }
            else if (c == '\r' || c == '\n')
            {
                if (c == '\r' && index + 1 < text.Length && text[index + 1] == '\n')
                {
                    index++;
                }
                row.Add(field.ToString());
                field.Clear();
                rows.Add(row);
                row = new List<string>();
            }
            else
            {
                field.Append(c);
            }
            index++;
        }
        if (field.Length > 0 || row.Count > 0)
        {
            row.Add(field.ToString());
            rows.Add(row);
        }
        return rows;
    }

    private static string WithTempDir(Func<string, string> body)
    {
        var directory = Directory.CreateTempSubdirectory();
        try
        {
            return body(directory.FullName);
        }
        finally
        {
            directory.Delete(true);
        }
    }

    [Fact]
    public void UndoRedoAddAndComplete()
    {
        var store = new TaskStore();
        var a = store.Add("a");
        store.Add("b");
        store.Complete(a.Id);
        Assert.True(store.Undo());
        Assert.False(store.Get(a.Id).Done);
        Assert.True(store.Undo());
        Assert.Equal(new[] { "a" }, store.List().Select(t => t.Title).ToArray());
        Assert.True(store.Redo());
        Assert.Equal(new[] { "1:a", "2:b" }, store.List().Select(t => $"{t.Id}:{t.Title}").ToArray());
        Assert.True(store.Redo());
        Assert.True(store.Get(a.Id).Done);
        Assert.False(store.Redo());
    }

    [Fact]
    public void UndoOnEmptyReturnsFalse()
    {
        Assert.False(new TaskStore().Undo());
        Assert.False(new TaskStore().Redo());
    }

    [Fact]
    public void NewOperationClearsRedo()
    {
        var store = new TaskStore();
        store.Add("a");
        store.Undo();
        store.Add("c");
        Assert.False(store.Redo());
        Assert.Equal(new[] { "c" }, store.List().Select(t => t.Title).ToArray());
    }

    [Fact]
    public void ExportCsv()
    {
        var text = WithTempDir(directory =>
        {
            var store = new TaskStore();
            store.Add("say \"hi\", now");
            var done = store.Add("b");
            store.Complete(done.Id);
            var path = Path.Combine(directory, "out.csv");
            store.ExportCsv(path);
            return File.ReadAllText(path);
        });
        var rows = ReadCsv(text);
        Assert.Equal(3, rows.Count);
        Assert.Equal(new[] { "id", "title", "done" }, rows[0].ToArray());
        Assert.Equal(new[] { "1", "say \"hi\", now", "false" }, rows[1].ToArray());
        Assert.Equal(new[] { "2", "b", "true" }, rows[2].ToArray());
    }

    [Fact]
    public void ImportCsvWithErrors()
    {
        var directory = Directory.CreateTempSubdirectory();
        try
        {
            var path = Path.Combine(directory.FullName, "in.csv");
            File.WriteAllText(path,
                "id,title,done\n" +
                "3,\"x, y\",TRUE\n" +
                "abc,bad id,false\n" +
                "3,duplicate,false\n" +
                "5,  ,false\n" +
                "6,bad done,maybe\n" +
                "7,ok,false\n" +
                "0,zero,false\n");
            var (store, errors) = TaskStore.ImportCsv(path);
            Assert.Equal(new[] { "3|x, y|True", "7|ok|False" }, store.List().Select(t => $"{t.Id}|{t.Title}|{t.Done}").ToArray());
            Assert.Equal(new[] { 3, 4, 5, 6, 8 }, errors.Select(e => e.Line).ToArray());
            Assert.All(errors, e => Assert.False(string.IsNullOrEmpty(e.Message)));
            Assert.Equal(8, store.Add("next").Id);
        }
        finally
        {
            directory.Delete(true);
        }
    }

    [Fact]
    public void CsvRoundtrip()
    {
        var directory = Directory.CreateTempSubdirectory();
        try
        {
            var store = new TaskStore();
            store.Add("one");
            store.Complete(store.Add("two").Id);
            var path = Path.Combine(directory.FullName, "rt.csv");
            store.ExportCsv(path);
            var (loaded, errors) = TaskStore.ImportCsv(path);
            Assert.Empty(errors);
            Assert.Equal(store.List().Select(t => $"{t.Id}|{t.Title}|{t.Done}").ToArray(), loaded.List().Select(t => $"{t.Id}|{t.Title}|{t.Done}").ToArray());
        }
        finally
        {
            directory.Delete(true);
        }
    }
}
