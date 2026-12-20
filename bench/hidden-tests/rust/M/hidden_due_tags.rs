use std::path::PathBuf;

use tracker::{Date, ListFilter, Task, TaskStore, TrackerError};

fn today() -> Date {
    Date::new(2026, 6, 15)
}

fn make_store() -> TaskStore {
    let mut store = TaskStore::new();
    store.add_with("past", Some(Date::new(2026, 6, 1)), &["work", "urgent", "work"]).unwrap();
    store.add_with("future", Some(Date::new(2026, 7, 1)), &["work"]).unwrap();
    store.add_with("nodue", None, &["home"]).unwrap();
    let done = store.add_with("past-done", Some(Date::new(2026, 5, 1)), &["work"]).unwrap();
    store.complete(done.id).unwrap();
    store
}

fn titles(tasks: Vec<Task>) -> Vec<String> {
    tasks.into_iter().map(|task| task.title).collect()
}

fn temp_path(name: &str) -> PathBuf {
    let dir = std::env::temp_dir().join(format!("tracker-hidden-m-{}-{}", std::process::id(), name));
    let _ = std::fs::remove_dir_all(&dir);
    std::fs::create_dir_all(&dir).unwrap();
    dir.join("tasks.json")
}

#[test]
fn defaults() {
    let mut store = TaskStore::new();
    let task = store.add("x").unwrap();
    assert_eq!(task.due, None);
    assert!(task.tags.is_empty());
}

#[test]
fn tags_deduplicated_in_order() {
    assert_eq!(make_store().get(1).unwrap().tags, vec!["work", "urgent"]);
}

#[test]
fn overdue_filter() {
    let filter = ListFilter { overdue: true, today: Some(today()), ..Default::default() };
    assert_eq!(titles(make_store().list_filtered(&filter).unwrap()), vec!["past"]);
}

#[test]
fn overdue_requires_today() {
    let filter = ListFilter { overdue: true, ..Default::default() };
    assert_eq!(make_store().list_filtered(&filter).unwrap_err(), TrackerError::MissingToday);
}

#[test]
fn tag_filter() {
    let filter = ListFilter { tag: Some("work".to_string()), ..Default::default() };
    assert_eq!(titles(make_store().list_filtered(&filter).unwrap()), vec!["past", "future", "past-done"]);
}

#[test]
fn filters_combine() {
    let filter = ListFilter { overdue: true, today: Some(today()), tag: Some("home".to_string()), ..Default::default() };
    assert!(make_store().list_filtered(&filter).unwrap().is_empty());
}

#[test]
fn save_and_load_roundtrip() {
    let path = temp_path("roundtrip");
    let original = make_store();
    original.save(&path).unwrap();
    let mut loaded = TaskStore::load(&path).unwrap();
    let snapshot = |tasks: Vec<Task>| -> Vec<(u64, String, bool, Option<Date>, Vec<String>)> {
        tasks.into_iter().map(|t| (t.id, t.title, t.done, t.due, t.tags)).collect()
    };
    assert_eq!(snapshot(loaded.list()), snapshot(original.list()));
    assert_eq!(loaded.add("next").unwrap().id, 5);
}
