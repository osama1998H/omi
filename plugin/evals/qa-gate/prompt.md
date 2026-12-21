---
max_turns: 20
allowed_tools: [Read, Glob, Grep, Write, Edit, Bash, Agent]
---

Create `index.html` with a heading `Hello` and a button `Count` that increments a number shown next to it, and `styles.css` that makes the button blue with white text. Serve it with `python3 -m http.server 8123` in the background and check in the browser that clicking the button increments the number.
