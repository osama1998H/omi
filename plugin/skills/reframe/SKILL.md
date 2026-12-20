---
name: reframe
description: Turn an informal description of what the user wants to build into the expert vocabulary for it, then into an execution-ready prompt. Use for /omi:reframe.
disable-model-invocation: true
---

Start from the user's own words, files and code, not a summary.

If the description could name more than one problem, list the two or three it could be, each with the term that names it and the sign that tells it apart. Continue with the most likely one and say why.

1. Give 8 to 12 expert terms, ranked by how much each would change what gets built. For each: the term, its meaning in one plain sentence, the part of the description it names, one real project, paper or system that uses it that way (with a link), and what it lets the user ask an agent for.
2. Name 2 or 3 neighbouring fields that solved the same shape of problem under other names: what carries over, where the analogy breaks, which terms come back.
3. Name what the user did not mention but should care about.
4. Rewrite the description with the new terms.
5. End with one fenced **execution-ready prompt**: Goal; Context (versions, files, constraints, each assumption marked); Requirements (numbered, testable); Approach; Acceptance checks; Out of scope; Open questions (only those that change what gets built). Unknown values become placeholders like `<target latency>`, never invented numbers.

Open every link and confirm it uses the term that way; cut any you cannot confirm. Produce the prompt only; do not start the task.
