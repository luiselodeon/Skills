---
tags: [skill-creator]
max_turns: 60
timeout_seconds: 1500
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

our domain layer (app/domain) is supposed to be pure, time comes from the Clock port in app/domain/ports.py. but people keep calling datetime.now() / utcnow() directly in domain code and our tests are flaky around midnight UTC. we use ruff. add a lint check that enforces this so it fails CI. repo is the current dir.

Input files: pyproject.toml, app/, tests/
