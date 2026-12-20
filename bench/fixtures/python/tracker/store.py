from dataclasses import dataclass


@dataclass
class Task:
    id: int
    title: str
    done: bool = False


class TaskStore:
    def __init__(self) -> None:
        self._tasks: dict[int, Task] = {}
        self._next_id = 1

    def add(self, title: str) -> Task:
        if not title.strip():
            raise ValueError("empty title")
        task = Task(id=self._next_id, title=title.strip())
        self._tasks[task.id] = task
        self._next_id += 1
        return task

    def get(self, task_id: int) -> Task:
        if task_id not in self._tasks:
            raise KeyError(task_id)
        return self._tasks[task_id]

    def list(self) -> list[Task]:
        return sorted(self._tasks.values(), key=lambda task: task.id)

    def complete(self, task_id: int) -> Task:
        task = self.get(task_id)
        task.done = True
        return task
