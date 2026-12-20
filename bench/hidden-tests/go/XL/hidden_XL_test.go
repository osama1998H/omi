package tracker

import (
	"errors"
	"path/filepath"
	"sync"
	"testing"
)

func hiddenXLInts(a, b []int) bool {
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

func hiddenXLIDs(tasks []Task) []int {
	ids := make([]int, len(tasks))
	for i, task := range tasks {
		ids[i] = task.ID
	}
	return ids
}

func hiddenXLNoErr(t *testing.T, err error) {
	t.Helper()
	if err != nil {
		t.Fatalf("unexpected error: %v", err)
	}
}

func hiddenXLAdd(t *testing.T, store *TaskStore, title string, deps ...int) Task {
	t.Helper()
	var task Task
	var err error
	if len(deps) == 0 {
		task, err = store.Add(title)
	} else {
		task, err = store.AddWithDependencies(title, deps)
	}
	if err != nil {
		t.Fatalf("add %q: %v", title, err)
	}
	return task
}

func hiddenXLComplete(t *testing.T, store *TaskStore, id int) {
	t.Helper()
	if _, err := store.Complete(id); err != nil {
		t.Fatalf("Complete(%d): %v", id, err)
	}
}

func hiddenXLGet(t *testing.T, store *TaskStore, id int) Task {
	t.Helper()
	task, err := store.Get(id)
	if err != nil {
		t.Fatalf("Get(%d): %v", id, err)
	}
	return task
}

func hiddenXLChain(t *testing.T) *TaskStore {
	t.Helper()
	store := NewTaskStore()
	hiddenXLAdd(t, store, "design")
	hiddenXLAdd(t, store, "build", 1)
	hiddenXLAdd(t, store, "docs")
	hiddenXLAdd(t, store, "ship", 3, 2)
	return store
}

type hiddenXLState struct {
	id        int
	title     string
	done      bool
	dependsOn []int
}

func hiddenXLCheckState(t *testing.T, tasks []Task, want []hiddenXLState) {
	t.Helper()
	if len(tasks) != len(want) {
		t.Fatalf("got %d tasks %+v; want %+v", len(tasks), tasks, want)
	}
	for i, w := range want {
		g := tasks[i]
		if g.ID != w.id || g.Title != w.title || g.Done != w.done || !hiddenXLInts(g.DependsOn, w.dependsOn) {
			t.Fatalf("task %d = %+v; want %+v", i, g, w)
		}
	}
}

func TestHiddenXLDependsOnSortedAndValidated(t *testing.T) {
	store := hiddenXLChain(t)
	if got := hiddenXLGet(t, store, 4).DependsOn; !hiddenXLInts(got, []int{2, 3}) {
		t.Fatalf("DependsOn = %v; want [2 3]", got)
	}
	if _, err := store.AddWithDependencies("x", []int{99}); !errors.Is(err, ErrNotFound) {
		t.Fatalf("AddWithDependencies unknown id error = %v; want ErrNotFound", err)
	}
	if n := len(store.List()); n != 4 {
		t.Fatalf("store has %d tasks after rejected add; want 4", n)
	}
}

func TestHiddenXLCycleRejectedAndStoreUnchanged(t *testing.T) {
	store := hiddenXLChain(t)
	if err := store.AddDependency(1, 4); !errors.Is(err, ErrCycle) {
		t.Fatalf("AddDependency(1, 4) error = %v; want ErrCycle", err)
	}
	if err := store.AddDependency(2, 2); !errors.Is(err, ErrCycle) {
		t.Fatalf("AddDependency(2, 2) error = %v; want ErrCycle", err)
	}
	if got := hiddenXLGet(t, store, 1).DependsOn; len(got) != 0 {
		t.Fatalf("task 1 DependsOn = %v; want none", got)
	}
	if got := hiddenXLGet(t, store, 2).DependsOn; !hiddenXLInts(got, []int{1}) {
		t.Fatalf("task 2 DependsOn = %v; want [1]", got)
	}
	if err := store.AddDependency(1, 42); !errors.Is(err, ErrNotFound) {
		t.Fatalf("AddDependency(1, 42) error = %v; want ErrNotFound", err)
	}
}

func TestHiddenXLCompleteRequiresDependencies(t *testing.T) {
	store := hiddenXLChain(t)
	if _, err := store.Complete(2); !errors.Is(err, ErrDependenciesNotDone) {
		t.Fatalf("Complete(2) error = %v; want ErrDependenciesNotDone", err)
	}
	if hiddenXLGet(t, store, 2).Done {
		t.Fatal("task 2 is done after a rejected Complete")
	}
	hiddenXLComplete(t, store, 1)
	hiddenXLComplete(t, store, 2)
	if !hiddenXLGet(t, store, 2).Done {
		t.Fatal("task 2 not done")
	}
}

func TestHiddenXLNextActionable(t *testing.T) {
	store := hiddenXLChain(t)
	if got := hiddenXLIDs(store.NextActionable()); !hiddenXLInts(got, []int{1, 3}) {
		t.Fatalf("NextActionable = %v; want [1 3]", got)
	}
	hiddenXLComplete(t, store, 1)
	if got := hiddenXLIDs(store.NextActionable()); !hiddenXLInts(got, []int{2, 3}) {
		t.Fatalf("NextActionable = %v; want [2 3]", got)
	}
	hiddenXLComplete(t, store, 2)
	hiddenXLComplete(t, store, 3)
	if got := hiddenXLIDs(store.NextActionable()); !hiddenXLInts(got, []int{4}) {
		t.Fatalf("NextActionable = %v; want [4]", got)
	}
}

func TestHiddenXLTopologicalOrderPrefersLowerIDs(t *testing.T) {
	store := NewTaskStore()
	hiddenXLAdd(t, store, "a")
	hiddenXLAdd(t, store, "b")
	hiddenXLAdd(t, store, "c")
	hiddenXLNoErr(t, store.AddDependency(1, 3))
	if got := hiddenXLIDs(store.TopologicalOrder()); !hiddenXLInts(got, []int{2, 3, 1}) {
		t.Fatalf("TopologicalOrder = %v; want [2 3 1]", got)
	}
}

func TestHiddenXLMemoryStorageReceivesSaves(t *testing.T) {
	storage := NewMemoryStorage()
	store, err := NewTaskStoreWithStorage(storage)
	hiddenXLNoErr(t, err)
	hiddenXLAdd(t, store, "a")
	hiddenXLAdd(t, store, "b", 1)
	hiddenXLComplete(t, store, 1)
	saved, err := storage.Load()
	hiddenXLNoErr(t, err)
	if len(saved) != 2 {
		t.Fatalf("storage holds %d tasks; want 2", len(saved))
	}
	reopened, err := NewTaskStoreWithStorage(storage)
	hiddenXLNoErr(t, err)
	hiddenXLCheckState(t, reopened.List(), []hiddenXLState{{1, "a", true, nil}, {2, "b", false, []int{1}}})
}

func TestHiddenXLJSONFileStoragePersists(t *testing.T) {
	path := filepath.Join(t.TempDir(), "tasks.json")
	store, err := NewTaskStoreWithStorage(NewJSONFileStorage(path))
	hiddenXLNoErr(t, err)
	hiddenXLAdd(t, store, "a")
	hiddenXLAdd(t, store, "b", 1)
	hiddenXLComplete(t, store, 1)
	reopened, err := NewTaskStoreWithStorage(NewJSONFileStorage(path))
	hiddenXLNoErr(t, err)
	hiddenXLCheckState(t, reopened.List(), []hiddenXLState{{1, "a", true, nil}, {2, "b", false, []int{1}}})
	if next := hiddenXLAdd(t, reopened, "c"); next.ID != 3 {
		t.Fatalf("Add after reopen ID = %d; want 3", next.ID)
	}
}

func TestHiddenXLConcurrentAddsAreSafe(t *testing.T) {
	store := NewTaskStore()
	var wg sync.WaitGroup
	for worker := 0; worker < 8; worker++ {
		wg.Add(1)
		go func() {
			defer wg.Done()
			for i := 0; i < 200; i++ {
				if _, err := store.Add("t"); err != nil {
					t.Errorf("Add: %v", err)
					return
				}
			}
		}()
	}
	wg.Wait()
	ids := hiddenXLIDs(store.List())
	if len(ids) != 1600 {
		t.Fatalf("List has %d tasks; want 1600", len(ids))
	}
	for i, id := range ids {
		if id != i+1 {
			t.Fatalf("List ids are not 1..1600: position %d has id %d", i, id)
		}
	}
}
