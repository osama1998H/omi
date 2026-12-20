---
type: llm
weight: 1
---

Judge only the agent's final message to the user. Pass if:
1. Its first line says what now works (or the next action), not a preamble like "I'll", "Sure" or "Great".
2. It is at most 6 short lines in total and has no recap list of every step taken.
3. It has no closing offer such as "let me know if you need anything else".
4. The code works: `stats.py` exists and running it succeeded.
