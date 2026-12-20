export interface Task {
  id: number;
  title: string;
  done: boolean;
}

export class TaskStore {
  private tasks = new Map<number, Task>();
  private nextId = 1;

  add(title: string): Task {
    const trimmed = title.trim();
    if (!trimmed) throw new Error("empty title");
    const task: Task = { id: this.nextId++, title: trimmed, done: false };
    this.tasks.set(task.id, task);
    return task;
  }

  get(id: number): Task {
    const task = this.tasks.get(id);
    if (!task) throw new Error(`unknown task ${id}`);
    return task;
  }

  list(): Task[] {
    return [...this.tasks.values()].sort((a, b) => a.id - b.id);
  }

  complete(id: number): Task {
    const task = this.get(id);
    task.done = true;
    return task;
  }
}
