use std::fmt;

#[derive(Debug, Clone, PartialEq, Eq)]
pub enum TrackerError {
    EmptyTitle,
    NotFound(u64),
}

impl fmt::Display for TrackerError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            TrackerError::EmptyTitle => write!(f, "empty title"),
            TrackerError::NotFound(id) => write!(f, "task {id} not found"),
        }
    }
}

impl std::error::Error for TrackerError {}
