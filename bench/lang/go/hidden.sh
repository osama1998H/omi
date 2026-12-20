#!/bin/sh
work="$1"
src="$2"
total=0
for file in "$src"/*_test.go; do
	[ -f "$file" ] || continue
	count=$(grep -c '^func TestHidden' "$file")
	total=$((total + count))
done
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cp -R "$work"/. "$tmp"/
rm -f "$tmp"/*_test.go
cp "$src"/*_test.go "$tmp"/
cd "$tmp" || { echo "HIDDEN 0 $total"; exit 0; }
GOTOOLCHAIN=local
export GOTOOLCHAIN
race=""
if go test -race -vet=off -count=1 -run '^$' . >/dev/null 2>&1; then
	race="-race"
fi
out=$(go test $race -vet=off -count=1 -timeout 180s -json -run '^TestHidden' . 2>&1)
printf '%s\n' "$out" | grep -v '^{' >&2
printf '%s\n' "$out" | grep -E '"Action":"(output|build-output)"' | grep -E -e '"Action":"build-output"' -e '--- FAIL|panic:|_test.go:[0-9]+:|DATA RACE|timed out' | sed -e 's/.*"Output":"//' -e 's/\\n"}$//' -e 's/\\t/    /g' >&2
passed=$(printf '%s\n' "$out" | grep '"Action":"pass"' | grep -o '"Test":"TestHidden[^"/]*"' | sort -u | wc -l | tr -d ' ')
if [ "$passed" -gt "$total" ]; then
	passed=$total
fi
echo "HIDDEN $passed $total"
exit 0
