package tracker

import (
	"errors"
	"testing"
)

func TestAddAssignsIncrementingIDs(t *testing.T) {
	store := NewTaskStore()
	first, err := store.Add("a")
	if err != nil || first.ID != 1 {
		t.Fatalf("first Add = %+v, %v; want ID 1", first, err)
	}
	second, err := store.Add("b")
	if err != nil || second.ID != 2 {
		t.Fatalf("second Add = %+v, %v; want ID 2", second, err)
	}
}

func TestAddTrimsTitle(t *testing.T) {
	task, err := NewTaskStore().Add("  write docs  ")
	if err != nil || task.Title != "write docs" {
		t.Fatalf("Add = %+v, %v; want title %q", task, err, "write docs")
	}
}

func TestAddRejectsBlankTitle(t *testing.T) {
	if _, err := NewTaskStore().Add("   "); err == nil {
		t.Fatal("Add of a blank title returned nil error")
	}
}

func TestListOrdersByID(t *testing.T) {
	store := NewTaskStore()
	store.Add("first")
	store.Add("second")
	tasks := store.List()
	if len(tasks) != 2 || tasks[0].Title != "first" || tasks[1].Title != "second" {
		t.Fatalf("List = %+v; want first, second", tasks)
	}
}

func TestCompleteMarksDone(t *testing.T) {
	store := NewTaskStore()
	task, _ := store.Add("x")
	if _, err := store.Complete(task.ID); err != nil {
		t.Fatalf("Complete: %v", err)
	}
	got, err := store.Get(task.ID)
	if err != nil || !got.Done {
		t.Fatalf("Get = %+v, %v; want done", got, err)
	}
}

func TestGetUnknownReturnsNotFound(t *testing.T) {
	if _, err := NewTaskStore().Get(99); !errors.Is(err, ErrNotFound) {
		t.Fatalf("Get(99) error = %v; want ErrNotFound", err)
	}
}
