package tracker

import (
	"errors"
	"path/filepath"
	"testing"
	"time"
)

var hiddenMToday = time.Date(2026, 6, 15, 0, 0, 0, 0, time.UTC)

func hiddenMDate(year int, month time.Month, day int) time.Time {
	return time.Date(year, month, day, 0, 0, 0, 0, time.UTC)
}

func hiddenMStrings(a, b []string) bool {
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

func hiddenMTitles(tasks []Task) []string {
	titles := make([]string, len(tasks))
	for i, task := range tasks {
		titles[i] = task.Title
	}
	return titles
}

func hiddenMDay(value time.Time) string {
	if value.IsZero() {
		return "none"
	}
	return value.Format("2006-01-02")
}

func hiddenMStore(t *testing.T) *TaskStore {
	t.Helper()
	store := NewTaskStore()
	adds := []struct {
		title string
		opts  AddOptions
	}{
		{"past", AddOptions{Due: hiddenMDate(2026, 6, 1), Tags: []string{"work", "urgent", "work"}}},
		{"future", AddOptions{Due: hiddenMDate(2026, 7, 1), Tags: []string{"work"}}},
		{"nodue", AddOptions{Tags: []string{"home"}}},
		{"past-done", AddOptions{Due: hiddenMDate(2026, 5, 1), Tags: []string{"work"}}},
	}
	for _, add := range adds {
		if _, err := store.AddWithOptions(add.title, add.opts); err != nil {
			t.Fatalf("AddWithOptions(%q): %v", add.title, err)
		}
	}
	if _, err := store.Complete(4); err != nil {
		t.Fatalf("Complete(4): %v", err)
	}
	return store
}

func hiddenMFiltered(t *testing.T, opts ListOptions) []string {
	t.Helper()
	tasks, err := hiddenMStore(t).ListFiltered(opts)
	if err != nil {
		t.Fatalf("ListFiltered(%+v): %v", opts, err)
	}
	return hiddenMTitles(tasks)
}

func TestHiddenMDefaults(t *testing.T) {
	task, err := NewTaskStore().Add("x")
	if err != nil {
		t.Fatalf("Add: %v", err)
	}
	if !task.Due.IsZero() || len(task.Tags) != 0 {
		t.Fatalf("Add = %+v; want zero Due and no tags", task)
	}
}

func TestHiddenMTagsDeduplicatedInOrder(t *testing.T) {
	task, err := hiddenMStore(t).Get(1)
	if err != nil || !hiddenMStrings(task.Tags, []string{"work", "urgent"}) {
		t.Fatalf("Get(1) = %+v, %v; want tags [work urgent]", task, err)
	}
}

func TestHiddenMOverdueFilter(t *testing.T) {
	got := hiddenMFiltered(t, ListOptions{Overdue: true, Today: hiddenMToday})
	if !hiddenMStrings(got, []string{"past"}) {
		t.Fatalf("overdue titles = %v; want [past]", got)
	}
}

func TestHiddenMOverdueRequiresToday(t *testing.T) {
	_, err := hiddenMStore(t).ListFiltered(ListOptions{Overdue: true})
	if !errors.Is(err, ErrTodayRequired) {
		t.Fatalf("ListFiltered without Today error = %v; want ErrTodayRequired", err)
	}
}

func TestHiddenMTagFilter(t *testing.T) {
	got := hiddenMFiltered(t, ListOptions{Tag: "work"})
	if !hiddenMStrings(got, []string{"past", "future", "past-done"}) {
		t.Fatalf("tag titles = %v; want [past future past-done]", got)
	}
}

func TestHiddenMFiltersCombine(t *testing.T) {
	got := hiddenMFiltered(t, ListOptions{Overdue: true, Today: hiddenMToday, Tag: "home"})
	if len(got) != 0 {
		t.Fatalf("combined titles = %v; want none", got)
	}
}

func TestHiddenMSaveAndLoadRoundtrip(t *testing.T) {
	path := filepath.Join(t.TempDir(), "tasks.json")
	original := hiddenMStore(t)
	if err := original.Save(path); err != nil {
		t.Fatalf("Save: %v", err)
	}
	loaded, err := Load(path)
	if err != nil {
		t.Fatalf("Load: %v", err)
	}
	want := original.List()
	got := loaded.List()
	if len(got) != len(want) {
		t.Fatalf("loaded %d tasks; want %d", len(got), len(want))
	}
	for i := range want {
		w, g := want[i], got[i]
		if g.ID != w.ID || g.Title != w.Title || g.Done != w.Done || hiddenMDay(g.Due) != hiddenMDay(w.Due) || !hiddenMStrings(g.Tags, w.Tags) {
			t.Fatalf("loaded task %+v; want %+v", g, w)
		}
	}
	next, err := loaded.Add("next")
	if err != nil || next.ID != 5 {
		t.Fatalf("Add after Load = %+v, %v; want ID 5", next, err)
	}
}
