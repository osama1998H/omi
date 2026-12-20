#!/bin/sh
work="$1"
src=$(cd "$2" 2>/dev/null && pwd -P) || src="$2"
limit="${HIDDEN_TIMEOUT:-300}"

total=0
for file in "$src"/*.rs; do
    [ -f "$file" ] || continue
    count=$(grep -c '#\[test\]' "$file")
    total=$((total + count))
done

if ! cd "$work" 2>/dev/null; then
    echo "HIDDEN 0 $total"
    exit 0
fi

mkdir -p tests
rm -f tests/hidden_*.rs
names=""
for file in "$src"/*.rs; do
    [ -f "$file" ] || continue
    base=$(basename "$file" .rs)
    case "$base" in
        hidden_*) name="$base" ;;
        *) name="hidden_$base" ;;
    esac
    cp "$file" "tests/$name.rs"
    names="$names $name"
done

root=$(pwd -P)
log=$(mktemp "${TMPDIR:-/tmp}/hidden-rust.XXXXXX")
passed=0
for name in $names; do
    if ! cargo test --quiet --test "$name" --no-run >>"$log" 2>&1; then
        continue
    fi
    out=$(mktemp "${TMPDIR:-/tmp}/hidden-rust.XXXXXX")
    set -m
    cargo test --test "$name" --no-fail-fast >"$out" 2>&1 &
    pid=$!
    set +m
    ( sleep "$limit" && { kill -TERM -"$pid"; pkill -f "^$root/.*/$name-[0-9a-f]+( |\$)"; } ) >/dev/null 2>&1 &
    watchdog=$!
    wait "$pid" 2>/dev/null
    pkill -P "$watchdog" >/dev/null 2>&1
    kill "$watchdog" >/dev/null 2>&1
    count=$(grep -c '^test .* \.\.\. ok$' "$out")
    passed=$((passed + count))
    cat "$out" >>"$log"
    rm -f "$out"
done

tail -n 60 "$log"
rm -f "$log"
echo "HIDDEN $passed $total"
exit 0
