package tracker

import (
	"cmp"
	"errors"
	"fmt"
	"slices"
	"strings"
)

var (
	ErrEmptyTitle = errors.New("empty title")
	ErrNotFound   = errors.New("task not found")
)

type Task struct {
	ID    int
	Title string
	Done  bool
}

type TaskStore struct {
	tasks  map[int]*Task
	nextID int
}

func NewTaskStore() *TaskStore {
	return &TaskStore{tasks: make(map[int]*Task), nextID: 1}
}

func (s *TaskStore) Add(title string) (Task, error) {
	title = strings.TrimSpace(title)
	if title == "" {
		return Task{}, ErrEmptyTitle
	}
	task := &Task{ID: s.nextID, Title: title}
	s.tasks[task.ID] = task
	s.nextID++
	return *task, nil
}

func (s *TaskStore) Get(id int) (Task, error) {
	task, ok := s.tasks[id]
	if !ok {
		return Task{}, fmt.Errorf("%w: %d", ErrNotFound, id)
	}
	return *task, nil
}

func (s *TaskStore) List() []Task {
	tasks := make([]Task, 0, len(s.tasks))
	for _, task := range s.tasks {
		tasks = append(tasks, *task)
	}
	slices.SortFunc(tasks, func(a, b Task) int { return cmp.Compare(a.ID, b.ID) })
	return tasks
}

func (s *TaskStore) Complete(id int) (Task, error) {
	task, ok := s.tasks[id]
	if !ok {
		return Task{}, fmt.Errorf("%w: %d", ErrNotFound, id)
	}
	task.Done = true
	return *task, nil
}
