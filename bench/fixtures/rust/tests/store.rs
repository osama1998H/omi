use tracker::{TaskStore, TrackerError};

#[test]
fn add_assigns_incrementing_ids() {
    let mut store = TaskStore::new();
    assert_eq!(store.add("a").unwrap().id, 1);
    assert_eq!(store.add("b").unwrap().id, 2);
}

#[test]
fn add_strips_title() {
    let mut store = TaskStore::new();
    assert_eq!(store.add("  write docs  ").unwrap().title, "write docs");
}

#[test]
fn add_rejects_blank_title() {
    let mut store = TaskStore::new();
    assert_eq!(store.add("   "), Err(TrackerError::EmptyTitle));
}

#[test]
fn list_orders_by_id() {
    let mut store = TaskStore::new();
    store.add("first").unwrap();
    store.add("second").unwrap();
    let titles: Vec<String> = store.list().into_iter().map(|task| task.title).collect();
    assert_eq!(titles, vec!["first", "second"]);
}

#[test]
fn complete_marks_done() {
    let mut store = TaskStore::new();
    let task = store.add("x").unwrap();
    store.complete(task.id).unwrap();
    assert!(store.get(task.id).unwrap().done);
}

#[test]
fn get_unknown_returns_not_found() {
    let store = TaskStore::new();
    assert_eq!(store.get(99), Err(TrackerError::NotFound(99)));
}
