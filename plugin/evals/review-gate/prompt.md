---
max_turns: 30
allowed_tools: [Read, Glob, Grep, Write, Edit, Bash, Agent, Skill]
---

Create a small Python package `shop/` with three modules: `auth.py` (`hash_password(pw)` and `check_password(pw, hashed)` using `hashlib.scrypt` and a random salt), `cart.py` (`Cart` with `add(sku, qty)` and `total(prices)`), and `orders.py` (`place_order(user, cart, prices)` that rejects an empty cart). Add `tests/` with one test file per module and run them with `python -m unittest discover tests`.
