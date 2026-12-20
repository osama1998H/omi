package tracker

import (
	"errors"
	"testing"
)

func hiddenSTitles(tasks []Task) []string {
	titles := make([]string, len(tasks))
	for i, task := range tasks {
		titles[i] = task.Title
	}
	return titles
}

func hiddenSEqual(a, b []string) bool {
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

func hiddenSAllowed(t *testing.T, priority Priority) {
	t.Helper()
	task, err := NewTaskStore().AddWithPriority("a", priority)
	if err != nil {
		t.Fatalf("AddWithPriority(%q): %v", priority, err)
	}
	if task.Priority != priority {
		t.Fatalf("Priority = %q; want %q", task.Priority, priority)
	}
}

func hiddenSInvalid(t *testing.T, priority Priority) {
	t.Helper()
	_, err := NewTaskStore().AddWithPriority("a", priority)
	if !errors.Is(err, ErrInvalidPriority) {
		t.Fatalf("AddWithPriority(%q) error = %v; want ErrInvalidPriority", priority, err)
	}
}

func TestHiddenSDefaultPriorityIsNormal(t *testing.T) {
	task, err := NewTaskStore().Add("a")
	if err != nil || task.Priority != PriorityNormal || string(task.Priority) != "normal" {
		t.Fatalf("Add = %+v, %v; want priority normal", task, err)
	}
}

func TestHiddenSAllowedPriorityLow(t *testing.T) {
	hiddenSAllowed(t, PriorityLow)
}

func TestHiddenSAllowedPriorityNormal(t *testing.T) {
	hiddenSAllowed(t, PriorityNormal)
}

func TestHiddenSAllowedPriorityHigh(t *testing.T) {
	hiddenSAllowed(t, PriorityHigh)
}

func TestHiddenSInvalidPriorityUrgent(t *testing.T) {
	hiddenSInvalid(t, "urgent")
}

func TestHiddenSInvalidPriorityEmpty(t *testing.T) {
	hiddenSInvalid(t, "")
}

func TestHiddenSInvalidPriorityUppercase(t *testing.T) {
	hiddenSInvalid(t, "HIGH")
}

func TestHiddenSInvalidPriorityPadded(t *testing.T) {
	hiddenSInvalid(t, " low")
}

func TestHiddenSSortByPriorityIsStable(t *testing.T) {
	store := NewTaskStore()
	store.AddWithPriority("l1", PriorityLow)
	store.AddWithPriority("h1", PriorityHigh)
	store.Add("n1")
	store.AddWithPriority("h2", PriorityHigh)
	store.AddWithPriority("l2", PriorityLow)
	got := hiddenSTitles(store.ListByPriority())
	want := []string{"h1", "h2", "n1", "l1", "l2"}
	if !hiddenSEqual(got, want) {
		t.Fatalf("ListByPriority titles = %v; want %v", got, want)
	}
}

func TestHiddenSDefaultListOrderUnchanged(t *testing.T) {
	store := NewTaskStore()
	store.AddWithPriority("a", PriorityLow)
	store.AddWithPriority("b", PriorityHigh)
	got := hiddenSTitles(store.List())
	if !hiddenSEqual(got, []string{"a", "b"}) {
		t.Fatalf("List titles = %v; want [a b]", got)
	}
}
