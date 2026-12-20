#!/bin/sh
work="$1"
cd "$work" || exit 1
GOTOOLCHAIN=local
export GOTOOLCHAIN
if ls hidden_*_test.go >/dev/null 2>&1; then
	tmp=$(mktemp -d)
	trap 'rm -rf "$tmp"' EXIT
	cp -R . "$tmp"/
	rm -f "$tmp"/hidden_*_test.go
	cd "$tmp" || exit 1
	go test -count=1 ./...
	exit $?
fi
go test -count=1 ./...
