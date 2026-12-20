package tracker

import (
	"encoding/csv"
	"os"
	"path/filepath"
	"testing"
)

type hiddenLRow struct {
	id    int
	title string
	done  bool
}

func hiddenLRows(tasks []Task) []hiddenLRow {
	rows := make([]hiddenLRow, len(tasks))
	for i, task := range tasks {
		rows[i] = hiddenLRow{task.ID, task.Title, task.Done}
	}
	return rows
}

func hiddenLRowsEqual(a, b []hiddenLRow) bool {
	if len(a) != len(b) {
		return false
	}
	for i := range a {
		if a[i] != b[i] {
			return false
		}
	}
	return true
}

func hiddenLMust(t *testing.T) func(Task, error) Task {
	t.Helper()
	return func(task Task, err error) Task {
		t.Helper()
		if err != nil {
			t.Fatalf("unexpected error: %v", err)
		}
		return task
	}
}

func TestHiddenLUndoRedoAddAndComplete(t *testing.T) {
	store := NewTaskStore()
	a := hiddenLMust(t)(store.Add("a"))
	hiddenLMust(t)(store.Add("b"))
	hiddenLMust(t)(store.Complete(a.ID))
	if !store.Undo() {
		t.Fatal("first Undo returned false")
	}
	if got, err := store.Get(a.ID); err != nil || got.Done {
		t.Fatalf("after undoing Complete, Get = %+v, %v; want not done", got, err)
	}
	if !store.Undo() {
		t.Fatal("second Undo returned false")
	}
	if got := hiddenLRows(store.List()); !hiddenLRowsEqual(got, []hiddenLRow{{1, "a", false}}) {
		t.Fatalf("after undoing Add, List = %+v; want only a", got)
	}
	if !store.Redo() {
		t.Fatal("first Redo returned false")
	}
	if got := hiddenLRows(store.List()); !hiddenLRowsEqual(got, []hiddenLRow{{1, "a", false}, {2, "b", false}}) {
		t.Fatalf("after redoing Add, List = %+v; want a(1), b(2)", got)
	}
	if !store.Redo() {
		t.Fatal("second Redo returned false")
	}
	if got, err := store.Get(a.ID); err != nil || !got.Done {
		t.Fatalf("after redoing Complete, Get = %+v, %v; want done", got, err)
	}
	if store.Redo() {
		t.Fatal("third Redo returned true; want false")
	}
}

func TestHiddenLUndoRedoOnEmptyReturnFalse(t *testing.T) {
	if NewTaskStore().Undo() {
		t.Fatal("Undo on a new store returned true")
	}
	if NewTaskStore().Redo() {
		t.Fatal("Redo on a new store returned true")
	}
}

func TestHiddenLNewOperationClearsRedo(t *testing.T) {
	store := NewTaskStore()
	hiddenLMust(t)(store.Add("a"))
	store.Undo()
	hiddenLMust(t)(store.Add("c"))
	if store.Redo() {
		t.Fatal("Redo after a new Add returned true")
	}
	tasks := store.List()
	if len(tasks) != 1 || tasks[0].Title != "c" {
		t.Fatalf("List = %+v; want only c", tasks)
	}
}

func TestHiddenLExportCSV(t *testing.T) {
	store := NewTaskStore()
	hiddenLMust(t)(store.Add(`say "hi", now`))
	done := hiddenLMust(t)(store.Add("b"))
	hiddenLMust(t)(store.Complete(done.ID))
	path := filepath.Join(t.TempDir(), "out.csv")
	if err := store.ExportCSV(path); err != nil {
		t.Fatalf("ExportCSV: %v", err)
	}
	file, err := os.Open(path)
	if err != nil {
		t.Fatalf("open: %v", err)
	}
	defer file.Close()
	rows, err := csv.NewReader(file).ReadAll()
	if err != nil {
		t.Fatalf("parse exported CSV: %v", err)
	}
	want := [][]string{{"id", "title", "done"}, {"1", `say "hi", now`, "false"}, {"2", "b", "true"}}
	if len(rows) != len(want) {
		t.Fatalf("rows = %q; want %q", rows, want)
	}
	for i := range want {
		if len(rows[i]) != len(want[i]) {
			t.Fatalf("rows = %q; want %q", rows, want)
		}
		for j := range want[i] {
			if rows[i][j] != want[i][j] {
				t.Fatalf("rows = %q; want %q", rows, want)
			}
		}
	}
}

func TestHiddenLImportCSVWithErrors(t *testing.T) {
	path := filepath.Join(t.TempDir(), "in.csv")
	content := "id,title,done\n" +
		"3,\"x, y\",TRUE\n" +
		"abc,bad id,false\n" +
		"3,duplicate,false\n" +
		"5,  ,false\n" +
		"6,bad done,maybe\n" +
		"7,ok,false\n" +
		"0,zero,false\n"
	if err := os.WriteFile(path, []byte(content), 0o644); err != nil {
		t.Fatalf("write: %v", err)
	}
	store, errs, err := ImportCSV(path)
	if err != nil {
		t.Fatalf("ImportCSV: %v", err)
	}
	if got := hiddenLRows(store.List()); !hiddenLRowsEqual(got, []hiddenLRow{{3, "x, y", true}, {7, "ok", false}}) {
		t.Fatalf("imported = %+v; want 3 \"x, y\" done, 7 ok", got)
	}
	wantLines := []int{3, 4, 5, 6, 8}
	if len(errs) != len(wantLines) {
		t.Fatalf("errors = %+v; want lines %v", errs, wantLines)
	}
	for i, line := range wantLines {
		if errs[i].Line != line || errs[i].Message == "" {
			t.Fatalf("errors = %+v; want lines %v with messages", errs, wantLines)
		}
	}
	next, err := store.Add("next")
	if err != nil || next.ID != 8 {
		t.Fatalf("Add after import = %+v, %v; want ID 8", next, err)
	}
}

func TestHiddenLCSVRoundtrip(t *testing.T) {
	store := NewTaskStore()
	hiddenLMust(t)(store.Add("one"))
	two := hiddenLMust(t)(store.Add("two"))
	hiddenLMust(t)(store.Complete(two.ID))
	path := filepath.Join(t.TempDir(), "rt.csv")
	if err := store.ExportCSV(path); err != nil {
		t.Fatalf("ExportCSV: %v", err)
	}
	loaded, errs, err := ImportCSV(path)
	if err != nil || len(errs) != 0 {
		t.Fatalf("ImportCSV = %v, %+v; want no errors", err, errs)
	}
	if got, want := hiddenLRows(loaded.List()), hiddenLRows(store.List()); !hiddenLRowsEqual(got, want) {
		t.Fatalf("roundtrip = %+v; want %+v", got, want)
	}
}
