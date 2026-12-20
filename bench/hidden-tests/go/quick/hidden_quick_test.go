package tracker

import "testing"

func hiddenQuickCheckBlank(t *testing.T, title string) {
	t.Helper()
	_, err := NewTaskStore().Add(title)
	if err == nil {
		t.Fatalf("Add(%q) returned nil error", title)
	}
	if err.Error() != "Title cannot be empty" {
		t.Fatalf("Add(%q) error = %q; want %q", title, err.Error(), "Title cannot be empty")
	}
}

func TestHiddenQuickBlankTitleEmpty(t *testing.T) {
	hiddenQuickCheckBlank(t, "")
}

func TestHiddenQuickBlankTitleSpaces(t *testing.T) {
	hiddenQuickCheckBlank(t, "   ")
}

func TestHiddenQuickBlankTitleTabNewline(t *testing.T) {
	hiddenQuickCheckBlank(t, "\t\n")
}

func TestHiddenQuickValidTitleStillWorks(t *testing.T) {
	task, err := NewTaskStore().Add("ok")
	if err != nil || task.Title != "ok" {
		t.Fatalf("Add(%q) = %+v, %v", "ok", task, err)
	}
}
