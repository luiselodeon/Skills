---
tags: [skill-creator]
max_turns: 60
timeout_seconds: 1500
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

Twice this month we shipped a memory leak to prod because someone called setInterval inside a useEffect and never cleared it. In code review we keep writing "return a cleanup" and it still slips through. The React app is in the current folder (ESLint 9 flat config). Can you build a lint rule so CI catches this from now on?

Input files: package.json, eslint.config.js, src/
