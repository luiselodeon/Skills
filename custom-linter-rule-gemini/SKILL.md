---
name: custom-linter-rule-gemini
description: Design, test-drive and ship a custom deterministic lint rule that enforces an architectural invariant or bans an anti-pattern - ESLint plugin rules (JS/TS), Python AST checkers (Flake8 plugin or standalone, since Ruff has no plugin API), and declarative ast-grep / Semgrep / GritQL (Biome) rules. Covers invariant analysis, TDD fixtures (valid/invalid), narrow AST selectors, root-cause diagnostic messages, safe autofix, and observe-before-enforce calibration over the repo. Use whenever the user wants to write a lint rule, AST check, custom ESLint/Flake8/ast-grep/Semgrep rule, enforce layer or import boundaries, forbid an API or pattern, turn a recurring code-review comment, incident or GEMINI.md / AGENTS.md instruction into an automated check, or asks "how do I stop people (or agents) from doing X in the code", even if they never say "linter".
---

# Custom Linter Rule

Turn a convention that lives in prose (a review comment, an incident postmortem, a line in GEMINI.md or AGENTS.md) into a deterministic check that runs on every change. Prose instructions get forgotten or rationalized away by humans and agents alike; a lint rule doesn't. But a bad rule is worse than none: false positives teach everyone to add `// eslint-disable` reflexively, and vague messages produce cosmetic patches instead of real fixes. This workflow exists to produce rules that are precise, explain themselves, and are proven on the real codebase before they block anyone.

Work through the steps in order. Each step produces something concrete; don't skip ahead to writing AST code — most bad rules come from starting there.

## Step 0 — Detect the stack and pick the engine

Look before asking: `package.json` / `eslint.config.*` / `.eslintrc*`, `pyproject.toml` / `setup.cfg` / `.flake8` / `ruff.toml`, `sgconfig.yml`, `.semgrep*`, `biome.json`, `.pre-commit-config.yaml`, CI workflows. Note the linter versions — APIs differ between majors (ESLint 8 vs 9 flat config, Biome 1 vs 2).

| Situation | Engine | Reference |
|---|---|---|
| JS/TS project already on ESLint | Local ESLint plugin rule | `references/eslint.md` |
| Python project (Ruff, Flake8, Pylint or none) | Ruff config if it covers it, else Flake8 plugin or standalone `ast` checker | `references/python-ast.md` |
| Pattern is purely syntactic, multi-language, or the repo already uses ast-grep/Semgrep/Biome | Declarative rule (ast-grep, Semgrep, GritQL) | `references/declarative.md` |

Prefer the engine the repo already runs in CI — a rule in a tool nobody runs enforces nothing. Read only the reference for the engine you chose.

## Step 1 — Specify the invariant (and try to avoid writing a rule)

Write a short rule spec before anything else, and show it to the user (ask with the CLI's interactive question tool if it has one, otherwise in chat):

```
Rule id:      <prefix>/<kebab-name>       (e.g. arch/no-domain-to-infra-import)
Invariant:    one sentence, stated positively ("domain code gets time from an injected Clock")
Origin:       the incident / recurring review comment / instruction this comes from
Scope:        paths or file globs where it applies, and where it explicitly does not
Violations:   2-4 concrete code shapes that must be reported
Look-alikes:  2-4 shapes that resemble violations but are legitimate
Fix:          the correct pattern; whether a mechanical rewrite is always safe
```

Look-alikes matter as much as violations: they are where false positives come from, and they become your valid fixtures in Step 2. If you can't name the origin, ask — a rule with no story behind it is usually a style preference, and style preferences belong in the formatter or nowhere.

Then walk this ladder and **stop at the first rung that fully enforces the invariant**, because each rung down costs more to write and maintain:

1. **Types or API design** — can the wrong thing be made unrepresentable? (Make the constructor private, remove the export, take a `Clock` parameter, use a branded type.) If yes, propose that instead of a rule.
2. **Configuration of an existing rule** — ESLint `no-restricted-imports`, `no-restricted-syntax` (accepts AST selectors), `no-restricted-properties`, `import/no-restricted-paths`; Ruff `TID251` banned-api, `TID252`, per-file ignores; Semgrep/ast-grep community rules. A config entry with a good `message` is a complete solution when it covers the look-alikes correctly.
3. **Declarative pattern** (ast-grep / Semgrep / GritQL) — when the shape is syntactic and a pattern plus `inside`/`not` constraints captures it.
4. **Custom AST rule** — when you need scope analysis, alias tracking, cross-node state within a file, an autofix, or options.

Tell the user which rung you landed on and why the ones above it don't suffice. Even on rung 2 you still do Steps 2, 4 and 5 — fixtures, a good message, and calibration apply to configured rules too.

## Step 2 — Fixtures first (red)

Write the test cases before the rule, then run them and watch them fail. A test suite you've never seen fail doesn't prove anything.

- **Invalid cases**: every violation shape from the spec. Assert the exact `messageId`/code, line and column — not just "some error" — so a rule that fires on the wrong node fails the test. If there's a fix, assert the exact output.
- **Valid cases**: every look-alike, plus the usual traps:
  - the same name from a different module, a local variable shadowing it, a method with the same name on another object;
  - the pattern inside a string, comment, or template literal;
  - the pattern in a file outside the rule's scope (if scope is enforced inside the rule rather than by config);
  - the *correct* pattern from the spec's Fix line — it must pass.
- **Alias cases** when imports are involved: `import { x as y }`, `import * as ns`, `from m import x as y`, `import m as alias`, re-exports. Decide explicitly which you catch; document the ones you don't.

Aim for roughly as many valid cases as invalid ones. Engine-specific test harness syntax is in the reference file.

## Step 3 — Implement the narrowest rule (green)

- Subscribe to the most specific node type or selector that can match (`CallExpression[callee.name="setInterval"]`, not `Program` plus a manual walk; `ast.Call`, not `ast.walk` over everything twice). Narrow selectors are both faster and less likely to over-match.
- Resolve identifiers properly: track what a name was imported as and check scope/shadowing, instead of matching raw text. String matching on source text is the most common cause of false positives.
- Keep rules per-file and side-effect free: no filesystem or network I/O at lint time, no re-parsing other files, no global caches that depend on file order. Path scoping belongs in config (`files`/`ignores`, `per-file-ignores`, `files:` in ast-grep) where possible, so the rule stays reusable.
- Make thresholds and allowlists options with a schema, not constants.

Run the fixtures until green. When a case is ambiguous, prefer under-reporting and document the gap — a missed violation can be caught in review; a false positive erodes trust in every rule.

## Step 4 — Write the diagnostic message (and the fix)

The message is read by someone (or an agent) who has never seen the rule spec. It must let them fix the root cause without opening the rule source. Use this shape:

```
<What was found>. <Why it's a problem in this codebase>. <What to do instead, concretely>.
```

- Bad: `Unexpected setInterval.`
- Good: `setInterval() inside useEffect without a cleanup function. The interval keeps running after the component unmounts, leaking timers and updating stale state. Return () => clearInterval(id) from the effect.`

Name the correct API or pattern, not just the forbidden one; an agent told only "don't do X" will find the nearest syntactic workaround (which your rule may not catch). Link to the ADR or doc if one exists (`meta.docs.url`).

**Autofix** only when the rewrite is semantics-preserving in every case the rule matches — same behavior, no new imports that could collide, no comments lost. If it's correct only most of the time, offer it as a *suggestion* (editor quick-fix the human confirms) instead of an automatic fix. If no mechanical rewrite exists, don't offer one; the message carries the fix.

## Step 5 — Verify and calibrate (observe before enforce)

1. Run the rule's test suite; all green.
2. Run the rule over the **whole repository at warning severity** (observe mode) and capture the output in machine-readable form.
3. Triage every hit as a true positive or a false positive. For each false positive: add it to the valid fixtures, fix the rule, rerun. Repeat until false positives are zero or explicitly accepted.
4. Time the rule on the full repo compared to a run without it; a single rule that adds noticeably to lint time is doing too much work (usually a broad selector or repeated traversal).
5. Recommend an enforcement plan based on what you found:
   - 0 hits → enable as `error` now.
   - A handful of true positives → fix them in this change (or a follow-up) and enable as `error`.
   - Many true positives → ship as `warn`, fix them incrementally, flip to `error` when the count reaches zero; or use a baseline/allowlist of existing files so new code is enforced immediately.

Don't flip a new rule straight to blocking on a codebase you haven't run it on.

## Where the rule lives

Keep rules and their tests out of application code — e.g. `tools/lint-rules/`, `eslint-rules/`, `lint/` — so an ordinary product change can't quietly weaken the check that judges it. Concretely:

- rule tests run as their own CI step, independent of app tests;
- suggest a CODEOWNERS entry for the rules directory if the repo uses CODEOWNERS;
- suppressions (`eslint-disable`, `noqa`, `nosemgrep`) for this rule should require a reason comment; mention `eslint-comments/require-description` or equivalent if available.

Follow the repo's existing layout if it already has a place for custom rules.

## Definition of done

- [ ] Rule spec written; ladder rung justified.
- [ ] Fixtures: invalid cases assert message id, line, column (and fix output); valid cases cover look-alikes and the correct pattern.
- [ ] Test suite passes, and was seen failing first.
- [ ] Message states what, why, and what to do instead; fix/suggestion only where safe.
- [ ] Rule is per-file, no I/O, narrow selectors; observe-mode run time noted.
- [ ] Observe-mode run over the repo done; every hit triaged; enforcement plan stated.
- [ ] Docs for the rule with **Incorrect** and **Correct** examples (a short markdown file next to the rule, or `meta.docs`).
- [ ] Rule wired into the project's lint config and CI.

## Report back

End with a short summary for the user:

```
Rule: <id> (<engine>, ladder rung N: <why>)
Files: <rule, tests, docs, config changes>
Tests: <N valid / M invalid, all passing>
Observe run: <X hits: Y true positives, Z false positives fixed> in <time>
Enforcement: <warn|error> — <plan>
Known gaps: <alias/dynamic cases deliberately not covered>
```
