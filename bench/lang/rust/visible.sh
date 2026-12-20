#!/bin/sh
work="$1"
cd "$work" || exit 1
set -- --lib
for file in tests/*.rs; do
    [ -f "$file" ] || continue
    name=$(basename "$file" .rs)
    case "$name" in
        hidden_*) continue ;;
    esac
    set -- "$@" --test "$name"
done
cargo test --quiet --no-fail-fast "$@"
