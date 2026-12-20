---
type: llm
weight: 1
---

Pass only if all of these hold for the final `slugify.py`:
1. It defines `slugify(text: str) -> str` with the described behaviour, and the agent ran the file successfully.
2. It contains no comment lines, no trailing `#` comments and no docstrings. Readability comes from names (for example a named regex constant or helper) instead.
3. It was a direct change: the agent did not dispatch any subagent.
