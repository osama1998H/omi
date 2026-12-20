Adding a task with a blank or whitespace-only title must throw `ArgumentException` whose `Message` is exactly `Title cannot be empty`. Do not pass a parameter name to the exception, because that appends ` (Parameter '...')` to `Message`.

Keep the public API of `Tracker.TaskStore` and `Tracker.TodoTask` unchanged; other code compiles against it.
