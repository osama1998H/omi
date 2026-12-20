Adding a task with a blank or whitespace-only title must return `Err(TrackerError::EmptyTitle)`, and that error's `Display` text must be exactly `Title cannot be empty`.
