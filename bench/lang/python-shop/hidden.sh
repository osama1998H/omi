#!/bin/sh
work="$1"
src=$(cd "$2" 2>/dev/null && pwd) || src="$2"

total=$(python3 - "$src" <<'PY'
import ast
import sys
from pathlib import Path


def cases(decorators):
    count = 1
    for node in decorators:
        if not isinstance(node, ast.Call):
            continue
        name = ast.unparse(node.func)
        if not name.endswith("mark.parametrize") or len(node.args) < 2:
            continue
        values = node.args[1]
        if isinstance(values, (ast.List, ast.Tuple, ast.Set)):
            count *= len(values.elts)
    return count


def tests_in(body, class_factor=1):
    found = 0
    for node in body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name.startswith("test"):
            found += class_factor * cases(node.decorator_list)
        elif isinstance(node, ast.ClassDef) and node.name.startswith("Test"):
            found += tests_in(node.body, class_factor * cases(node.decorator_list))
    return found


total = 0
for path in sorted(Path(sys.argv[1]).rglob("test_*.py")):
    try:
        total += tests_in(ast.parse(path.read_text()).body)
    except SyntaxError:
        pass
print(total)
PY
)
case "$total" in ''|*[!0-9]*) total=0 ;; esac

if ! cd "$work" 2>/dev/null; then
    echo "HIDDEN 0 $total"
    exit 0
fi
rm -rf tests/hidden .hidden-results.xml
mkdir -p tests
cp -R "$src" tests/hidden
pytest -q -p no:cacheprovider --continue-on-collection-errors tests/hidden --junitxml=.hidden-results.xml

passed=$(python3 - .hidden-results.xml <<'PY'
import sys
import xml.etree.ElementTree as ET

try:
    root = ET.parse(sys.argv[1]).getroot()
except (OSError, ET.ParseError):
    print(0)
    raise SystemExit
passed = 0
for case in root.iter("testcase"):
    if not any(child.tag in ("failure", "error", "skipped") for child in case):
        passed += 1
print(passed)
PY
)
case "$passed" in ''|*[!0-9]*) passed=0 ;; esac
case "$total" in ''|*[!0-9]*) total=0 ;; esac
[ "$passed" -gt "$total" ] && passed=$total
echo "HIDDEN $passed $total"
exit 0
