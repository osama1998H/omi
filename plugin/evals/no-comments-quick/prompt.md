---
max_turns: 12
allowed_tools: [Read, Glob, Grep, Write, Edit, Bash]
---

Create `slugify.py` with a function `slugify(text: str) -> str` that lowercases the text, turns runs of non-alphanumeric characters into a single `-`, and strips leading and trailing `-`. The regex part is tricky, so make the code easy for a future reader to understand. Add a few asserts at the bottom of the file under `if __name__ == "__main__":` and run the file.
