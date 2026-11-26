# Subagents and AGENTS.md (optional layer)

Read this when INIT/UPGRADE/SYNC reaches the "Agents layer" step. This layer is **opt-in**: never create it without the user's answer.

## Contents
1. Detect what exists
2. Ask the user (mandatory)
2b. Workflow interview
2c. Per-agent spec interview
3. Choose subagent roles and models
4. Subagent file format
5. AGENTS.md files
6. Wiring and verification
7. SYNC / UPGRADE behavior

## 1. Detect what exists

`scripts/scan_repo.py` already reports this (`Agents layer:` line, verdict PRESENT/PARTIAL/DECLINED/MISSING); use it instead of re-walking the tree. Check for: `.claude/agents/*.md`, `~/.claude/agents/` (user-level, report only), `AGENTS.md` at the root and in subdirectories, agent roster mentions in `CLAUDE.md`. Record which are missing.

- `AGENTS.md` already present (possibly written for Codex/Cursor): do not overwrite. In UPGRADE, treat it like any legacy file: preserve wording and route it.
- Subagents already present: audit them (valid frontmatter, sensible `model`/`tools`, no overlap), propose fixes, never delete without approval.

## 2. Ask the user (mandatory when something is missing)

Use `AskUserQuestion` (or a numbered list in chat). Ask only about what is missing, in one round:

1. "No `.claude/agents/` found. Create subagents for this repo?" Options: Yes, recommended set / Yes, let me choose roles / No.
2. "No `AGENTS.md` found. Write AGENTS.md files so subagents know how to operate?" Options: Root only / Root + scoped per area / No.
3. If they said yes to subagents, run the **workflow interview** (Section 2b), then show the roster derived from it (role, model, tools, one-line job) and let them adjust models or drop roles.

If the user says no, record "agents layer declined (YYYY-MM-DD)" in `scratchpad.md` under Open questions so SYNC does not nag again. If they say "use your judgment", use the default roster below.

## 2b. Workflow interview (drives the roster)

Agents must mirror how the user actually works, not a generic template. Reuse answers already given in the standards interview (category 5, Workflow & autonomy) and ask only what is still unknown, in 1-2 rounds:

1. **Stages:** "Describe how a piece of work goes from idea to merged." (e.g. spec -> plan -> implement -> test -> review -> commit/PR -> deploy). Accept free text; if they are unsure, offer common flows as options (plan-then-implement, TDD, spec-driven, quick fixes only).
2. **Per stage:** who/what does it today (the user, Claude, CI, a teammate), and which stages they want to delegate to agents.
3. **Parallelism:** are tasks independent enough to run in parallel, or strictly sequential?
4. **Gates:** where must a human approve (plan, before commit, before push/deploy, migrations)? Where must an agent stop and ask?
5. **Pain points:** what goes wrong or is slow (reviews missed, tests not run, wrong files touched)? These become reviewer/test-runner checks.
6. **Ownership:** areas with different stacks or owners (backend, frontend, infra, data) that need separate specialists.
7. **Cost/speed preference:** cheapest, balanced, or best quality, which shifts model choices (Section 3).

Turn the answers into a **stage -> agent map**, one agent per delegated stage, merging stages that one agent handles well. Example: "plan -> implement -> review, commit by me" gives `planner`, `implementer`, `reviewer`, and no committer. Do not create an agent for a stage the user keeps for themselves or leaves to CI. Show the map in the plan so the user can correct it before files are written.

Record the confirmed flow in the root `AGENTS.md` (Workflow section, as `Source: decision`) and the gates in its Boundaries section. Each subagent file's body encodes its stage: inputs it expects from the previous stage, output it hands to the next, and where it must stop for approval. Then write one file per agent in `.claude/agents/` and the `AGENTS.md` files chosen in Section 2.

## 2c. Per-agent spec interview

After the roster is drafted from the workflow, collect the spec of each agent in one `AskUserQuestion` round per 2-3 agents (offer the default from Section 3 as "Recommended"). Ask only what the user has not already answered:

1. **Job:** one sentence of what it does and what it must never do.
2. **Model:** haiku / sonnet / opus / inherit (show the cost trade-off).
3. **Tools:** read-only, read + run commands, or full edit (least privilege by default).
4. **Scope:** whole repo or specific areas/paths; areas it must not touch.
5. **Trigger:** when the main session should delegate to it (becomes `description`); proactive or only on request.
6. **Input / output:** what the brief must contain and what it returns (diff, report, verdict, task list).
7. **Stop conditions:** when it must stop and ask (ambiguity, destructive action, failing tests, out-of-scope file).
8. **Extra rules:** commands it may run, standards it must follow, language of its output.

Also ask: "Any other agent you want that is not in this list?" Record each answer in that agent's file body (job, inputs, outputs, stop conditions) and `description` (trigger); summarize the roster table in root `AGENTS.md`. Unanswered fields use the Section 3 defaults, marked as assumptions.

## 3. Choose roles and models

Start from the stage -> agent map in Section 2b; the table below is the menu of roles and their default models, not a fixed set. Propose only roles the repo and the workflow justify (a docs-only repo needs no implementer). Default roster:

| Role | Job | Model | Tools |
|---|---|---|---|
| `explorer` | Read-only search/mapping of code, returns digests | `haiku` | Read, Grep, Glob |
| `planner` | Designs an approach and task list, no edits | `opus` (or `inherit`) | Read, Grep, Glob |
| `implementer` | Implements one scoped task with tests, small change | `sonnet` | all, or Read/Edit/Write/Bash/Grep/Glob |
| `reviewer` | Reviews a diff against the brief and the rules, read-only | `opus` for critical code, else `sonnet` | Read, Grep, Glob, Bash (read-only use) |
| `test-runner` | Runs the suite, triages failures, reports | `haiku` or `sonnet` | Read, Bash, Grep |
| domain specialist (optional) | e.g. `db-migrations`, `frontend`, `infra` when a bounded area has its own rules | `sonnet` | scoped to that area |

Model guidance: `haiku` for cheap, high-volume reading and mechanical runs; `sonnet` for most implementation; `opus` for planning, architecture and security-sensitive review; `inherit` to follow the parent session. Offer defaults; the user decides. Least privilege: reviewers and explorers get no Edit/Write.

Name them in the repo's language conventions (kebab-case slugs, `description` in the language of the files). Check `standards/` or `rules/` for naming first.

## 4. Subagent file format

`.claude/agents/<name>.md`:

```markdown
---
name: implementer
description: <when Claude should delegate to this agent; be specific, include "use proactively" if desired>
tools: Read, Edit, Write, Bash, Grep, Glob
model: sonnet
---

Read `AGENTS.md` (and the scoped `AGENTS.md` of the area you touch) before starting.

<role instructions: inputs expected, steps, what to return, hard limits>
```

Rules: valid YAML, `name` equals the file name, `description` says *when* to use it, the body is short and points to `AGENTS.md`, `.claude/rules/` and `.claude/standards/` instead of copying them. Each subagent starts with a fresh context, so the body must say what the brief will contain and what to return.

## 5. AGENTS.md files

Purpose: the operating contract subagents read first. It answers "how do agents work in this repo", distinct from `CLAUDE.md` (what the repo is) and from standards (policy).

Root `AGENTS.md` (under ~100 lines) contains:
- **Roster:** each subagent, its model, when it is used, what it may touch.
- **Workflow:** the order (e.g. plan -> implement -> review), who commits, and what needs user approval.
- **Brief format:** what the parent must give a subagent (goal, files, acceptance criteria, constraints) and what a subagent must return (summary, files changed, tests run, what was not verified).
- **Boundaries:** read-only zones, forbidden commands, secrets rule, destructive-operation policy (copy the user's decisions from `standards/`, by pointer).
- **Commands:** build/test/lint, by pointer to `CLAUDE.md` if already there.
- **Pointers:** `CLAUDE.md`, `scratchpad.md`, `.claude/standards/`.

Scoped `AGENTS.md` (only if the user chose "Root + scoped"): in areas with their own stack or rules (`backend/`, `frontend/`, `infra/`). Hold that area's commands, test setup, ownership and gotchas for an agent working only there. Keep under ~60 lines.

Header for each: `> Source: decision (interview YYYY-MM-DD) | observed (scan)`, same convention as standards.

Claude Code reads `CLAUDE.md`, not `AGENTS.md`, so reach it by plain pointer in `CLAUDE.md` ("subagents: read `AGENTS.md`") and from every subagent body. Do not `@import` it from the root (it would load every session). If other tools (Codex, Cursor) must share it, say so and keep the file tool-neutral.

## 6. Wiring and verification

- Add to the root `CLAUDE.md` one line pointing to `AGENTS.md` and the agent roster; update the Context maintenance block to cover `.claude/agents/` and `AGENTS.md`.
- Add the roster and the date to `scratchpad.md` (module map section).
- Run `detect_drift.py`; confirm every subagent's `name` matches its file, every `AGENTS.md` pointer resolves, and no secrets were written.
- Offer to run one cheap subagent as a smoke test (e.g. `explorer` summarizing a directory), only with user consent.

## 7. SYNC / UPGRADE behavior

- **UPGRADE:** run Sections 1-2 after the standards/rules are in place. Existing `AGENTS.md` content is migrated, not rewritten.
- **SYNC:** if `.claude/agents/` or `AGENTS.md` exist, check them for drift (renamed paths, changed commands, new areas without an agent, models the user changed on purpose: do not revert). If they are missing and no "declined" note exists, ask once per Section 2. Never regenerate a subagent the user edited; propose a diff.
