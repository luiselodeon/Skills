# Declarative rules: ast-grep, Semgrep, GritQL (Biome)

Declarative rules describe the code shape instead of walking the AST by hand. They are the cheapest custom rules to write and review, work across languages, and are usually enough when the invariant is syntactic ("X not inside Y", "call with these arguments", "import from here in files there"). Move to a programmatic rule when you need type information, real scope resolution, or non-trivial fixes.

## Contents
- Picking one
- ast-grep
- Semgrep
- GritQL in Biome
- Observe mode and timing

## Picking one

| Tool | Choose when | Tests built in |
|---|---|---|
| ast-grep (`sg`) | Fast, single binary, tree-sitter languages; repo has or can add `sgconfig.yml` | `sg test` with valid/invalid YAML + snapshots |
| Semgrep | Repo already runs Semgrep, or the rule needs taint/dataflow or metavariable regex/comparison | `semgrep --test` with `ruleid:` / `ok:` annotations |
| GritQL in Biome | Repo lints JS/TS/CSS with Biome 2.x and wants diagnostics in the same run | No dedicated harness: fixture files + `biome lint` |

If the repo has none of these and lints JS/TS with ESLint, an ESLint rule (or `no-restricted-syntax`) usually integrates better than adding a new tool.

## ast-grep

Project layout (created by `sg new project`, or by hand):

```yaml
# sgconfig.yml
ruleDirs: [lint/rules]
testConfigs:
  - testDir: lint/rule-tests
```

Rule:

```yaml
# lint/rules/no-unguarded-json-parse.yml
id: no-unguarded-json-parse
language: TypeScript          # use Tsx for .tsx files; one rule per language
severity: warning             # observe first; switch to error after calibration
message: JSON.parse() outside try/catch or safeJsonParse(). Malformed payloads throw and crash the request handler. Use safeJsonParse() from src/lib/json, which returns a Result.
note: |
  Incorrect: const body = JSON.parse(raw)
  Correct:   const body = safeJsonParse(raw); if (!body.ok) return badRequest(body.error)
files: ["src/**/*.ts"]
ignores: ["src/lib/json.ts"]
rule:
  pattern: JSON.parse($$$ARGS)
  not:
    inside:
      kind: try_statement
      stopBy: end
```

Useful operators: `pattern` (with `$VAR` single node, `$$$` many), `kind` (tree-sitter node type), `inside` / `has` / `precedes` / `follows` with `stopBy: end` to search all ancestors, `all` / `any` / `not`, `constraints` (metavariable `regex` or nested rules), `utils` for reusable sub-rules. Note `inside: { kind: try_statement }` also matches the `catch`/`finally` blocks; if that matters, match `inside: { kind: statement_block, inside: { kind: try_statement, field: body } }` or similar, and add fixtures for it. Discover node kinds with `sg run -p 'JSON.parse($A)' --debug-query=ast` or the online playground.

Fixes: `fix: safeJsonParse($$$ARGS)` rewrites with metavariables; only add it when the rewrite is always correct (here it isn't, since callers must handle the Result).

Tests:

```yaml
# lint/rule-tests/no-unguarded-json-parse-test.yml
id: no-unguarded-json-parse
valid:
  - "try { const x = JSON.parse(raw) } catch (e) { log(e) }"
  - "const x = safeJsonParse(raw)"
  - "const s = 'JSON.parse(raw)'"
  - "myJSON.parse(raw)"
invalid:
  - "const x = JSON.parse(raw)"
  - "function f(r: string) { return JSON.parse(r).id }"
```

```bash
sg test                 # fails on wrong valid/invalid classification
sg test -U              # accept/refresh snapshots after checking them (lint/rule-tests/__snapshots__)
sg test --skip-snapshot-tests   # classification only
```

Snapshots record the exact match ranges and labels, which is what pins line/column; review the snapshot diff before accepting it. Full `sg test` fails for *any* rule without a snapshot, including pre-existing ones; generate and commit them rather than switching CI to `--skip-snapshot-tests`.

Suppression: `// ast-grep-ignore: <rule-id>` on the line above the match. Put the reason on its own comment line — trailing text after the rule id can stop the ignore from being recognized.

Install without global setup: `npx @ast-grep/cli ...` (binary `sg` or `ast-grep`; on some Linux systems `sg` is a different command, use `ast-grep`).

## Semgrep

```yaml
# lint/semgrep/no-unguarded-json-parse.yaml
rules:
  - id: no-unguarded-json-parse
    languages: [typescript]
    severity: WARNING
    message: >-
      JSON.parse() outside try/catch. Malformed payloads throw and crash the handler.
      Use safeJsonParse() from src/lib/json, which returns a Result.
    paths:
      include: ["src/"]
      exclude: ["src/lib/json.ts"]
    patterns:
      - pattern: JSON.parse(...)
      - pattern-not-inside: |
          try { ... } catch ($E) { ... }
```

Tests live in a file with the same basename next to the rule, annotated line-by-line:

```ts
// lint/semgrep/no-unguarded-json-parse.ts
// ruleid: no-unguarded-json-parse
const a = JSON.parse(raw);

// ok: no-unguarded-json-parse
try { const b = JSON.parse(raw); } catch (e) {}
```

Run `semgrep --test lint/semgrep/`. Annotations are on the line before the expected finding, which pins the line. Semgrep is Linux/macOS first; on Windows use WSL or Docker (`docker run --rm -v "$PWD:/src" semgrep/semgrep semgrep --test /src/lint/semgrep`).

Useful when ast-grep can't: `metavariable-regex`, `metavariable-comparison`, `pattern-either`, `focus-metavariable`, and `mode: taint` for source-to-sink flows.

## GritQL in Biome

Biome 2.x can load GritQL plugins that emit diagnostics during `biome lint`. Check the installed version first (`npx biome --version`) and the current plugin docs, since the plugin API is newer than the rest of Biome.

```grit
// lint/biome/no-unguarded-json-parse.grit
`JSON.parse($args)` as $call where {
  not $call <: within `try { $_ } catch ($_) { $_ }`,
  register_diagnostic(
    span = $call,
    message = "JSON.parse() outside try/catch. Malformed payloads throw and crash the handler. Use safeJsonParse() from src/lib/json.",
    severity = "warn"
  )
}
```

```json
// biome.json
{ "plugins": ["./lint/biome/no-unguarded-json-parse.grit"] }
```

There is no built-in test runner for plugins: keep `lint/biome/fixtures/valid.ts` and `invalid.ts`, and a small test (node or shell) that runs `biome lint --reporter=json <fixture>` and asserts the diagnostics' count and positions.

## Observe mode and timing

```bash
sg scan --json > lint-observe.json                    # ast-grep (severity: warning keeps exit code 0 unless --error)
semgrep --config lint/semgrep --json -o lint-observe.json
npx biome lint --reporter=json . > lint-observe.json
```

Time the full run (`time sg scan`, `semgrep --time`). Triage each finding; every false positive becomes a `valid` test case before you touch the rule. Promote `severity` to `error` only after the triage.
