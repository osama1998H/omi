use std::collections::BTreeMap;

use crate::error::TrackerError;

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Task {
    pub id: u64,
    pub title: String,
    pub done: bool,
}

#[derive(Debug)]
pub struct TaskStore {
    tasks: BTreeMap<u64, Task>,
    next_id: u64,
}

impl Default for TaskStore {
    fn default() -> Self {
        Self::new()
    }
}

impl TaskStore {
    pub fn new() -> Self {
        TaskStore {
            tasks: BTreeMap::new(),
            next_id: 1,
        }
    }

    pub fn add(&mut self, title: &str) -> Result<Task, TrackerError> {
        let title = title.trim();
        if title.is_empty() {
            return Err(TrackerError::EmptyTitle);
        }
        let task = Task {
            id: self.next_id,
            title: title.to_string(),
            done: false,
        };
        self.tasks.insert(task.id, task.clone());
        self.next_id += 1;
        Ok(task)
    }

    pub fn get(&self, id: u64) -> Result<Task, TrackerError> {
        self.tasks.get(&id).cloned().ok_or(TrackerError::NotFound(id))
    }

    pub fn list(&self) -> Vec<Task> {
        self.tasks.values().cloned().collect()
    }

    pub fn complete(&mut self, id: u64) -> Result<Task, TrackerError> {
        let task = self.tasks.get_mut(&id).ok_or(TrackerError::NotFound(id))?;
        task.done = true;
        Ok(task.clone())
    }
}
