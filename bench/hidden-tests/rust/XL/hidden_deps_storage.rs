use std::path::PathBuf;
use std::sync::Arc;
use std::thread;

use tracker::{InMemoryStorage, JsonFileStorage, Storage, TaskStore, TrackerError};

fn chain() -> TaskStore {
    let store = TaskStore::new();
    store.add("design").unwrap();
    store.add_with_deps("build", &[1]).unwrap();
    store.add("docs").unwrap();
    store.add_with_deps("ship", &[3, 2]).unwrap();
    store
}

fn ids(tasks: Vec<tracker::Task>) -> Vec<u64> {
    tasks.into_iter().map(|t| t.id).collect()
}

fn temp_path(name: &str) -> PathBuf {
    let dir = std::env::temp_dir().join(format!("tracker-hidden-xl-{}-{}", std::process::id(), name));
    let _ = std::fs::remove_dir_all(&dir);
    std::fs::create_dir_all(&dir).unwrap();
    dir.join("tasks.json")
}

#[test]
fn depends_on_sorted_and_validated() {
    let store = chain();
    assert_eq!(store.get(4).unwrap().depends_on, vec![2, 3]);
    assert_eq!(store.add_with_deps("x", &[99]).unwrap_err(), TrackerError::NotFound(99));
    assert_eq!(store.list().len(), 4);
}

#[test]
fn cycle_rejected_and_store_unchanged() {
    let store = chain();
    assert_eq!(store.add_dependency(1, 4).unwrap_err(), TrackerError::Cycle);
    assert_eq!(store.add_dependency(2, 2).unwrap_err(), TrackerError::Cycle);
    assert!(store.get(1).unwrap().depends_on.is_empty());
    assert_eq!(store.get(2).unwrap().depends_on, vec![1]);
    assert_eq!(store.add_dependency(1, 42).unwrap_err(), TrackerError::NotFound(42));
}

#[test]
fn complete_requires_dependencies() {
    let store = chain();
    assert_eq!(store.complete(2).unwrap_err(), TrackerError::Blocked(2));
    assert!(!store.get(2).unwrap().done);
    store.complete(1).unwrap();
    store.complete(2).unwrap();
    assert!(store.get(2).unwrap().done);
}

#[test]
fn next_actionable() {
    let store = chain();
    assert_eq!(ids(store.next_actionable()), vec![1, 3]);
    store.complete(1).unwrap();
    assert_eq!(ids(store.next_actionable()), vec![2, 3]);
    store.complete(2).unwrap();
    store.complete(3).unwrap();
    assert_eq!(ids(store.next_actionable()), vec![4]);
}

#[test]
fn topological_order_prefers_lower_ids() {
    let store = TaskStore::new();
    store.add("a").unwrap();
    store.add("b").unwrap();
    store.add("c").unwrap();
    store.add_dependency(1, 3).unwrap();
    assert_eq!(ids(store.topological_order()), vec![2, 3, 1]);
}

#[test]
fn in_memory_storage_receives_saves() {
    let storage = Arc::new(InMemoryStorage::new());
    let store = TaskStore::with_storage(storage.clone()).unwrap();
    store.add("a").unwrap();
    store.add_with_deps("b", &[1]).unwrap();
    store.complete(1).unwrap();
    assert_eq!(storage.load().unwrap().len(), 2);
    let reopened = TaskStore::with_storage(storage.clone()).unwrap();
    let state: Vec<(u64, bool, Vec<u64>)> = reopened.list().into_iter().map(|t| (t.id, t.done, t.depends_on)).collect();
    assert_eq!(state, vec![(1, true, vec![]), (2, false, vec![1])]);
}

#[test]
fn json_file_storage_persists() {
    let path = temp_path("json");
    let store = TaskStore::with_storage(Arc::new(JsonFileStorage::new(path.clone()))).unwrap();
    store.add("a").unwrap();
    store.add_with_deps("b", &[1]).unwrap();
    store.complete(1).unwrap();
    let reopened = TaskStore::with_storage(Arc::new(JsonFileStorage::new(path.clone()))).unwrap();
    let state: Vec<(u64, String, bool, Vec<u64>)> =
        reopened.list().into_iter().map(|t| (t.id, t.title, t.done, t.depends_on)).collect();
    assert_eq!(state, vec![(1, "a".to_string(), true, vec![]), (2, "b".to_string(), false, vec![1])]);
    assert_eq!(reopened.add("c").unwrap().id, 3);
}

#[test]
fn concurrent_adds_are_safe() {
    let store = Arc::new(TaskStore::new());
    let workers: Vec<_> = (0..8)
        .map(|_| {
            let store = Arc::clone(&store);
            thread::spawn(move || {
                for _ in 0..200 {
                    store.add("t").unwrap();
                }
            })
        })
        .collect();
    for worker in workers {
        worker.join().unwrap();
    }
    let mut ids = ids(store.list());
    assert_eq!(ids.len(), 1600);
    ids.sort();
    ids.dedup();
    assert_eq!(ids, (1..=1600).collect::<Vec<u64>>());
}
