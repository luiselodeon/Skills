# Subagents and AGENTS.md (optional layer)

Read this when INIT/UPGRADE/SYNC reaches the "Agents layer" step. This layer is **opt-in**: never create it without the user's answer.

## Contents
1. Detect what exists
2. Ask the user (mandatory when missing or partial)
2b. Workflow interview
2c. Per-agent spec interview
3. Choose subagent roles and models
4. Subagent file format
5. AGENTS.md files
6. Wiring and verification
7. SYNC / UPGRADE behavior

## 1. Detect what exists

`scripts/scan_repo.py` already reports this (`Agents layer:` line, verdict `PRESENT` / `PARTIAL` / `DECLINED` / `MISSING`); use it instead of re-walking the tree. Check for: `.gemini/agents/*.md`, `~/.gemini/agents/` (user-level, report only), `AGENTS.md` at the root and in subdirectories, and agent roster mentions in `GEMINI.md`. Record which are missing.

- `AGENTS.md` already present (possibly written for Codex/Cursor/Claude): do not overwrite. In UPGRADE, treat it as active if wired to `GEMINI.md`/subagents, or migrate it like any legacy file while preserving wording.
- Subagents already present: audit them (valid frontmatter with `name` matching filename and `description`, sensible `model`/`tools`, no overlap), propose fixes, never delete without approval.

## 2. Ask the user (mandatory when `MISSING` or `PARTIAL`)

Use the CLI's interactive question tool if available (or a numbered list in chat). Ask only about what is missing, in one round:

1. "No `.gemini/agents/` found. Create custom subagents for this repo?" Options: Yes, workflow-tailored set / Yes, let me choose roles / No.
2. "No `AGENTS.md` found. Write `AGENTS.md` files so subagents know how to operate?" Options: Root only / Root + scoped per area / No.
3. If they said yes to subagents, run the **workflow interview** (Section 2b) and **per-agent spec interview** (Section 2c), then show the roster derived from it (role, model, tools, one-line job) and let them adjust models or drop roles.

If the user says no to the agents layer, record `agents layer declined (YYYY-MM-DD)` in `scratchpad.md` under Open questions so SYNC and UPGRADE do not nag again. If they say "use your judgment", use the default roster below.

## 2b. Workflow interview (drives the roster)

Agents must mirror how the user actually works, not a generic template. Reuse answers already given in the standards interview (category E, Workflow & autonomy) and ask only what is still unknown, in 1-2 rounds:

1. **Stages:** "Describe how a piece of work goes from idea to merged." (e.g. spec -> plan -> implement -> test -> review -> commit/PR -> deploy). Accept free text; if they are unsure, offer common flows as options (plan-then-implement, TDD, spec-driven, quick fixes only).
2. **Per stage:** who/what does it today (the user, Gemini, CI, a teammate), and which stages they want to delegate to subagents.
3. **Parallelism:** are tasks independent enough to run in parallel, or strictly sequential (orchestrator pipeline vs explicit `@agent` invocation)?
4. **Gates:** where must a human approve (plan, before commit, before push/deploy, migrations)? Where must a subagent stop and ask?
5. **Pain points:** what goes wrong or is slow (reviews missed, tests not run, wrong files touched)? These become reviewer/test-runner checks.
6. **Ownership:** areas with different stacks or owners (backend, frontend, infra, data) that need separate specialists or scoped `AGENTS.md` files.
7. **Cost/speed preference:** cheapest, balanced, or best quality, which shifts model choices (Section 3).

Turn the answers into a **stage -> agent map**, one agent per delegated stage, merging stages that one agent handles well. Example: "plan -> implement -> review, commit by me" gives `planner`, `implementer`, `reviewer`, and no committer. Do not create an agent for a stage the user keeps for themselves or leaves to CI. Show the map in the plan so the user can correct it before files are written.

Record the confirmed flow in the root `AGENTS.md` (Workflow section, as `Source: decision`) and the gates in its Boundaries section. Each subagent file's body encodes its stage: inputs it expects from the previous stage, output it hands to the next, and where it must stop for approval. Then write one file per agent in `.gemini/agents/` and the `AGENTS.md` files chosen in Section 2.

## 2c. Per-agent spec interview

After the roster is drafted from the workflow, collect the spec of each agent in one batched round per 2-3 agents (offer the default from Section 3 as "Recommended"). Ask only what the user has not already answered:

1. **Job:** one sentence of what it does and what it must never do.
2. **Model:** `inherit` (default) or a lighter/faster model when configured/requested for read-only work (explain the cost/speed trade-off).
3. **Tools:** strictly read-only (`read_file`, `grep_search`, `glob`), read + shell/tests, or full edit (`replace`, `write_file`, `run_shell_command`) — least privilege by default.
4. **Scope:** whole repo or specific areas/paths; areas it must not touch.
5. **Trigger:** when the main session should delegate to it (becomes `description`); proactive or only on `@agent` request.
6. **Input / output:** what the brief must contain and what it returns (diff, report, verdict, task list).
7. **Stop conditions:** when it must stop and ask (ambiguity, destructive action, failing tests, out-of-scope file).
8. **Extra rules:** commands it may run, standards it must follow, language of its output.

Also ask: "Any other agent you want that is not in this list?" Record each answer in that agent's file body (job, inputs, outputs, stop conditions) and `description` (trigger); summarize the roster table in root `AGENTS.md`. Unanswered fields use the Section 3 defaults, marked as assumptions.

## 3. Choose subagent roles and models

Start from the stage -> agent map in Section 2b; the table below is the menu of roles and their default permissions, not a fixed set. Propose only roles the repo and the workflow justify (a docs-only repo needs no implementer). Default roster menu:

| Role | Job | Model | Tools (least privilege) |
|---|---|---|---|
| `codebase-investigator` / `explorer` | Read-only search/mapping of code, returns digests | Lighter/faster model or `inherit` | `read_file`, `grep_search`, `glob` |
| `planner` | Designs an approach and task list, no edits | `inherit` | `read_file`, `grep_search`, `glob` |
| `implementer` | Implements one scoped task with tests, small change | `inherit` | `read_file`, `replace`, `write_file`, `run_shell_command`, `grep_search`, `glob` |
| `reviewer` | Reviews a diff against the brief and rules, read-only | `inherit` (or lighter for simple checks) | `read_file`, `grep_search`, `glob` |
| `test-runner` | Runs the suite, triages failures, reports | Lighter/faster model or `inherit` | `read_file`, `run_shell_command`, `grep_search`, `glob` |
| domain specialist (optional) | e.g. `api-reviewer`, `db-migrations`, `frontend` when an area has its own rules | `inherit` | scoped to that area |

Model guidance: use `inherit` by default so the subagent follows the active Gemini CLI model; only pin a lighter model when the user asks for cheaper/faster read-only or mechanical runs and confirms the model identifier valid in their Gemini CLI version. Least privilege: reviewers, planners, and explorers get no write/edit tools.

Name agents in the repo's naming style (kebab-case slugs matching the filename, `description` in the language of the files). Check `standards/` or `.gemini/rules/` for conventions first.

## 4. Subagent file format

`.gemini/agents/<name>.md` (see full example in `references/templates.md`):

```markdown
---
name: implementer
description: <when Gemini should delegate to this agent or when to invoke with @implementer>
kind: local
model: inherit
tools:
  - read_file
  - replace
  - write_file
  - run_shell_command
  - grep_search
  - glob
max_turns: 20
---

Read `AGENTS.md` (and the scoped `AGENTS.md` of the area you touch) before starting.

<role instructions: inputs expected, steps, what to return, stop conditions and hard limits>
```

Rules: valid YAML frontmatter, `name` equals the filename slug, `description` says *when* to use it, `kind: local`, least-privilege `tools`, and a short body that points to `AGENTS.md`, `.gemini/rules/` and `standards/` instead of copying them. Each subagent starts with a fresh context, so the body must state what the brief contains and what to return.

## 5. `AGENTS.md` files

Purpose: the operating contract subagents read first. It answers "how do agents work in this repo", distinct from `GEMINI.md` (what the repo is) and from `standards/` (policy).

Root `AGENTS.md` (under ~100 lines) contains:
- **Roster:** each subagent, its model, when it is used (`@agent` / trigger), what it may touch.
- **Workflow:** the stage order (e.g. plan -> implement -> review), who commits, and what needs user approval.
- **Brief format:** what the parent must give a subagent (goal, files, acceptance criteria, constraints) and what a subagent must return (summary, files changed, tests run, what was not verified).
- **Boundaries:** read-only zones, forbidden commands, secrets rule, destructive-operation policy (point to `standards/` instead of duplicating).
- **Commands:** build/test/lint, by pointer to `GEMINI.md` if already there.
- **Pointers:** `GEMINI.md`, `scratchpad.md`, `standards/`.

Scoped `AGENTS.md` (only if the user chose "Root + scoped"): in areas with their own stack, ownership, or boundaries (`apps/api/`, `frontend/`, `infra/`). Hold that area's local commands, test setup, ownership and gotchas for an agent working only there. Keep under ~60 lines.

Header for each: `> Source: decision (interview YYYY-MM-DD) | observed (scan)`, same convention as `standards/`.

**Wiring `AGENTS.md` in Gemini CLI (token trade-off):**
- Because Gemini CLI sends every loaded `GEMINI.md` (and its `@./imports`) on **every prompt**, `@./AGENTS.md`-importing a 100-line file from root `GEMINI.md` charges those tokens even in turns that use no subagents.
- **Default (token-efficient):** reach `AGENTS.md` by **plain pointer** in root `GEMINI.md` ("Subagents: read `AGENTS.md`") and from every `.gemini/agents/*.md` body.
- **Alternative (always-loaded / cross-tool):** `@./AGENTS.md`-import it from the matching `GEMINI.md` if the user wants the main orchestrator to see the routing table on every prompt without reading `AGENTS.md`, or configure `context.fileName` in `.gemini/settings.json` only with explicit consent.

## 6. Wiring and verification

- Add to root `GEMINI.md` a pointer to `AGENTS.md` and the agent roster (or `@./AGENTS.md` if the user chose eager loading); update the Context maintenance block to cover `.gemini/agents/` and `AGENTS.md`.
- Add the roster summary and date to `scratchpad.md` (Module map / Key decisions).
- Run `detect_drift.py`; confirm every subagent's `name` matches its filename, YAML frontmatter is valid, every `AGENTS.md` pointer/import resolves, and no secrets were written.
- Offer to run one cheap read-only subagent as a smoke test (e.g. `codebase-investigator` summarizing a directory), only with user consent.

## 7. SYNC / UPGRADE behavior

- **UPGRADE:** run Sections 1-2 after the standards/rules are in place. Existing active `AGENTS.md` content is preserved/routed, not rewritten from scratch.
- **SYNC:** if `.gemini/agents/` or `AGENTS.md` exist (`PRESENT`), check them for drift (renamed paths, changed commands, new areas without an agent, models the user changed on purpose: do not revert). If missing (`MISSING`) or half-configured (`PARTIAL`) and no `agents layer declined` note exists in `scratchpad.md`, ask once per Section 2 (only about the missing half if `PARTIAL`). Never regenerate a subagent the user edited; propose a diff.
