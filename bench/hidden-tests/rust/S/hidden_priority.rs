use tracker::{Priority, TaskStore, TrackerError};

fn add_with(priority: Priority) -> Priority {
    let mut store = TaskStore::new();
    store.add_with_priority("a", priority).unwrap().priority
}

fn assert_invalid(text: &str) {
    let result = text.parse::<Priority>();
    assert_eq!(result.unwrap_err(), TrackerError::InvalidPriority(text.to_string()));
}

#[test]
fn default_priority_is_normal() {
    let mut store = TaskStore::new();
    assert_eq!(store.add("a").unwrap().priority, Priority::Normal);
}

#[test]
fn allowed_priority_low() {
    assert_eq!(add_with(Priority::Low), Priority::Low);
}

#[test]
fn allowed_priority_normal() {
    assert_eq!(add_with(Priority::Normal), Priority::Normal);
}

#[test]
fn allowed_priority_high() {
    assert_eq!(add_with(Priority::High), Priority::High);
}

#[test]
fn valid_priority_strings_parse() {
    assert_eq!("low".parse::<Priority>().unwrap(), Priority::Low);
    assert_eq!("normal".parse::<Priority>().unwrap(), Priority::Normal);
    assert_eq!("high".parse::<Priority>().unwrap(), Priority::High);
}

#[test]
fn invalid_priority_urgent() {
    assert_invalid("urgent");
}

#[test]
fn invalid_priority_empty() {
    assert_invalid("");
}

#[test]
fn invalid_priority_uppercase() {
    assert_invalid("HIGH");
}

#[test]
fn sort_by_priority_is_stable() {
    let mut store = TaskStore::new();
    store.add_with_priority("l1", Priority::Low).unwrap();
    store.add_with_priority("h1", Priority::High).unwrap();
    store.add("n1").unwrap();
    store.add_with_priority("h2", Priority::High).unwrap();
    store.add_with_priority("l2", Priority::Low).unwrap();
    let titles: Vec<String> = store.list_by_priority().into_iter().map(|task| task.title).collect();
    assert_eq!(titles, vec!["h1", "h2", "n1", "l1", "l2"]);
}

#[test]
fn default_list_order_unchanged() {
    let mut store = TaskStore::new();
    store.add_with_priority("a", Priority::Low).unwrap();
    store.add_with_priority("b", Priority::High).unwrap();
    let titles: Vec<String> = store.list().into_iter().map(|task| task.title).collect();
    assert_eq!(titles, vec!["a", "b"]);
}
