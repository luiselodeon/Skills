---
tags: [skill-creator]
max_turns: 60
timeout_seconds: 1500
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

Postmortem action item: last Tuesday a partner sent a malformed body to POST /orders, JSON.parse threw, and the worker crashed and took the queue down for 40 minutes. We already run ast-grep in CI (sgconfig.yml is in the repo). Please add a rule so an unguarded JSON.parse can't land again. We already have safeJsonParse in src/lib/json.ts that people should use instead.

Input files: package.json, sgconfig.yml, lint/, src/
