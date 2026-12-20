use tracker::{TaskStore, TrackerError};

fn assert_blank_rejected(title: &str) {
    let mut store = TaskStore::new();
    let error = store.add(title).unwrap_err();
    assert_eq!(error, TrackerError::EmptyTitle);
    assert_eq!(error.to_string(), "Title cannot be empty");
}

#[test]
fn empty_title_message() {
    assert_blank_rejected("");
}

#[test]
fn spaces_title_message() {
    assert_blank_rejected("   ");
}

#[test]
fn tab_newline_title_message() {
    assert_blank_rejected("\t\n");
}

#[test]
fn valid_title_still_works() {
    let mut store = TaskStore::new();
    assert_eq!(store.add("ok").unwrap().title, "ok");
}
