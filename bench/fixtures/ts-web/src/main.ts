import { TaskStore } from "./store";
import { mountApp } from "./ui";

mountApp(document, new TaskStore());
