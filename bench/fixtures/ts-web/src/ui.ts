import { TaskStore } from "./store";

export function renderTasks(store: TaskStore, list: HTMLUListElement): void {
  list.replaceChildren(
    ...store.list().map((task) => {
      const item = document.createElement("li");
      item.textContent = task.title;
      item.dataset.id = String(task.id);
      if (task.done) item.classList.add("done");
      item.addEventListener("click", () => {
        store.complete(task.id);
        renderTasks(store, list);
      });
      return item;
    }),
  );
}

export function mountApp(root: Document, store: TaskStore): void {
  const form = root.getElementById("add-form") as HTMLFormElement;
  const input = root.getElementById("title") as HTMLInputElement;
  const error = root.getElementById("error") as HTMLParagraphElement;
  const list = root.getElementById("task-list") as HTMLUListElement;
  form.addEventListener("submit", (event) => {
    event.preventDefault();
    try {
      store.add(input.value);
      input.value = "";
      error.textContent = "";
    } catch (failure) {
      error.textContent = (failure as Error).message;
    }
    renderTasks(store, list);
  });
  renderTasks(store, list);
}
