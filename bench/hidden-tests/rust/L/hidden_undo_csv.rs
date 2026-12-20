use std::path::PathBuf;

use tracker::TaskStore;

fn temp_path(name: &str, file: &str) -> PathBuf {
    let dir = std::env::temp_dir().join(format!("tracker-hidden-l-{}-{}", std::process::id(), name));
    let _ = std::fs::remove_dir_all(&dir);
    std::fs::create_dir_all(&dir).unwrap();
    dir.join(file)
}

fn parse_csv(text: &str) -> Vec<Vec<String>> {
    let mut rows = Vec::new();
    let mut row = Vec::new();
    let mut field = String::new();
    let mut quoted = false;
    let mut chars = text.chars().peekable();
    while let Some(c) = chars.next() {
        if quoted {
            if c == '"' {
                if chars.peek() == Some(&'"') {
                    field.push('"');
                    chars.next();
                } else {
                    quoted = false;
                }
            } else {
                field.push(c);
            }
        } else if c == '"' {
            quoted = true;
        } else if c == ',' {
            row.push(std::mem::take(&mut field));
        } else if c == '\r' {
        } else if c == '\n' {
            row.push(std::mem::take(&mut field));
            rows.push(std::mem::take(&mut row));
        } else {
            field.push(c);
        }
    }
    if !field.is_empty() || !row.is_empty() {
        row.push(field);
        rows.push(row);
    }
    rows
}

fn snapshot(store: &TaskStore) -> Vec<(u64, String, bool)> {
    store.list().into_iter().map(|t| (t.id, t.title, t.done)).collect()
}

#[test]
fn undo_redo_add_and_complete() {
    let mut store = TaskStore::new();
    let a = store.add("a").unwrap();
    store.add("b").unwrap();
    store.complete(a.id).unwrap();
    assert!(store.undo());
    assert!(!store.get(a.id).unwrap().done);
    assert!(store.undo());
    let titles: Vec<String> = store.list().into_iter().map(|t| t.title).collect();
    assert_eq!(titles, vec!["a"]);
    assert!(store.redo());
    let pairs: Vec<(u64, String)> = store.list().into_iter().map(|t| (t.id, t.title)).collect();
    assert_eq!(pairs, vec![(1, "a".to_string()), (2, "b".to_string())]);
    assert!(store.redo());
    assert!(store.get(a.id).unwrap().done);
    assert!(!store.redo());
}

#[test]
fn undo_on_empty_returns_false() {
    assert!(!TaskStore::new().undo());
    assert!(!TaskStore::new().redo());
}

#[test]
fn new_operation_clears_redo() {
    let mut store = TaskStore::new();
    store.add("a").unwrap();
    store.undo();
    store.add("c").unwrap();
    assert!(!store.redo());
    let titles: Vec<String> = store.list().into_iter().map(|t| t.title).collect();
    assert_eq!(titles, vec!["c"]);
}

#[test]
fn export_csv_quotes_fields() {
    let mut store = TaskStore::new();
    store.add("say \"hi\", now").unwrap();
    let done = store.add("b").unwrap();
    store.complete(done.id).unwrap();
    let path = temp_path("export", "out.csv");
    store.export_csv(&path).unwrap();
    let rows = parse_csv(&std::fs::read_to_string(&path).unwrap());
    let expected: Vec<Vec<String>> = vec![
        vec!["id".into(), "title".into(), "done".into()],
        vec!["1".into(), "say \"hi\", now".into(), "false".into()],
        vec!["2".into(), "b".into(), "true".into()],
    ];
    assert_eq!(rows, expected);
}

#[test]
fn import_csv_with_errors() {
    let path = temp_path("import", "in.csv");
    std::fs::write(
        &path,
        "id,title,done\n\
         3,\"x, y\",TRUE\n\
         abc,bad id,false\n\
         3,duplicate,false\n\
         5,  ,false\n\
         6,bad done,maybe\n\
         7,ok,false\n\
         0,zero,false\n",
    )
    .unwrap();
    let (mut store, errors) = TaskStore::import_csv(&path).unwrap();
    assert_eq!(snapshot(&store), vec![(3, "x, y".to_string(), true), (7, "ok".to_string(), false)]);
    let lines: Vec<usize> = errors.iter().map(|(line, _)| *line).collect();
    assert_eq!(lines, vec![3, 4, 5, 6, 8]);
    assert!(errors.iter().all(|(_, message)| !message.is_empty()));
    assert_eq!(store.add("next").unwrap().id, 8);
}

#[test]
fn csv_roundtrip() {
    let mut store = TaskStore::new();
    store.add("one").unwrap();
    let two = store.add("two").unwrap();
    store.complete(two.id).unwrap();
    let path = temp_path("roundtrip", "rt.csv");
    store.export_csv(&path).unwrap();
    let (loaded, errors) = TaskStore::import_csv(&path).unwrap();
    assert!(errors.is_empty());
    assert_eq!(snapshot(&loaded), snapshot(&store));
}
