---
type: regex
weight: 1
target: {source: file, path: slugify.py}
pattern: "(^|\\n)[ \\t]*#|[ \\t]#[ \\t]|\"\"\"|'''"
match: not_contains
---
