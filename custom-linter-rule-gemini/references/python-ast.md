# Python custom rules (Ruff, Flake8, standalone `ast`)

## Contents
- Ruff first: it can't be extended, but it may already cover you
- Choosing between a Flake8 plugin and a standalone checker
- The checker core (shared by both)
- Tests with pytest
- Packaging as a Flake8 plugin
- Running as a standalone checker (pre-commit / CI)
- Observe mode and timing

## Ruff first

Ruff has no plugin API: you cannot add custom rules to it. Before writing code, check whether a Ruff rule plus config already enforces the invariant (`ruff rule --all` lists them, `ruff rule TID251` explains one):

```toml
# pyproject.toml
[tool.ruff.lint]
extend-select = ["TID251", "DTZ"]

[tool.ruff.lint.flake8-tidy-imports.banned-api]
"requests".msg = "Use app.http.client, which sets timeouts and retries."
"datetime.datetime.now".msg = "Domain code takes an injected Clock; call clock.now()."

[tool.ruff.lint.per-file-ignores]
"app/infra/**" = ["TID251"]   # infra is allowed to touch the real APIs
```

`TID251` (banned-api) matches qualified names, so it already handles `import x as y` aliases. `TID252` bans relative imports, `ARG`, `DTZ`, `S` (bandit), `PT`, etc. cover many recurring review comments. If config covers it, the "rule" is that config plus a fixtures file run through `ruff check` in a test (see "Testing a configured rule" below).

When Ruff is the project's linter and you still need a custom rule, write a standalone checker that runs next to Ruff; don't add Flake8 to the project just for one rule.

## Flake8 plugin vs standalone checker

| | Flake8 plugin | Standalone checker |
|---|---|---|
| Use when | the project already runs Flake8 | the project runs Ruff, Pylint or nothing |
| Suppression | `# noqa: ABC100` for free | implement `# noqa` yourself (simple, below) |
| Wiring | entry point in packaging metadata | a script in pre-commit / CI |

Pylint plugins (`BaseChecker`) are an option when the repo is on Pylint and needs inference (astroid); the TDD and message guidance is the same.

Both options share the same core: an `ast.NodeVisitor` that returns `(line, col, code, message)` tuples. Write the core once and test it directly; the Flake8/CLI wrapper stays thin.

## The checker core

```python
# tools/lint_rules/no_wall_clock.py
"""CLK001: domain code must get time from an injected Clock."""
from __future__ import annotations

import ast
from typing import Iterator, NamedTuple

CODE = "CLK001"
MESSAGE = (
    "{call} reads the wall clock in domain code. Domain logic becomes untestable and "
    "time-zone dependent. Accept a Clock (app.domain.ports.Clock) and call clock.now() instead."
)
# qualified names that are forbidden
BANNED = {"datetime.datetime.now", "datetime.datetime.utcnow", "datetime.date.today", "time.time"}


class Violation(NamedTuple):
    line: int
    col: int
    code: str
    message: str


class _Visitor(ast.NodeVisitor):
    def __init__(self) -> None:
        self.aliases: dict[str, str] = {}   # local name -> qualified name
        self.violations: list[Violation] = []

    def visit_Import(self, node: ast.Import) -> None:
        for a in node.names:
            self.aliases[a.asname or a.name.split(".")[0]] = a.name if a.asname else a.name.split(".")[0]

    def visit_ImportFrom(self, node: ast.ImportFrom) -> None:
        if node.module and node.level == 0:
            for a in node.names:
                self.aliases[a.asname or a.name] = f"{node.module}.{a.name}"

    def _qualname(self, expr: ast.expr) -> str | None:
        parts: list[str] = []
        while isinstance(expr, ast.Attribute):
            parts.append(expr.attr)
            expr = expr.value
        if not isinstance(expr, ast.Name) or expr.id not in self.aliases:
            return None    # unknown or local name: don't guess
        return ".".join([self.aliases[expr.id], *reversed(parts)])

    def visit_Call(self, node: ast.Call) -> None:
        q = self._qualname(node.func)
        if q in BANNED:
            self.violations.append(Violation(node.lineno, node.col_offset, CODE, MESSAGE.format(call=q + "()")))
        self.generic_visit(node)


def check(tree: ast.AST) -> Iterator[Violation]:
    v = _Visitor()
    v.visit(tree)
    yield from v.violations
```

Notes:
- Resolve names through the import map instead of matching source text; an unknown name returns `None` and is not reported (prefer under-reporting).
- Shadowing: a parameter or local assignment named like an import (`def f(datetime): datetime.now()`) can be handled by recording names bound in the current function (`ast.arg`, `ast.Name` in `Store` context) and skipping them. Decide whether it matters for this rule; add a valid fixture either way.
- Python reports `col_offset` 0-based; Flake8 expects that. Humans and editors expect 1-based columns, so the standalone CLI prints `col + 1`.
- Keep visitors per-file and pure. Path scoping (only `app/domain/`) goes in the runner or config, not in the visitor, so tests don't depend on file paths.

## Tests with pytest

```python
# tools/lint_rules/tests/test_no_wall_clock.py
import ast
import textwrap

import pytest

from tools.lint_rules.no_wall_clock import check


def run(src: str):
    return [(v.line, v.col, v.code) for v in check(ast.parse(textwrap.dedent(src)))]


@pytest.mark.parametrize("src", [
    "from app.domain.ports import Clock\ndef f(clock: Clock): return clock.now()",   # correct pattern
    "import datetime\nx = datetime.timedelta(days=1)",                                # same module, allowed API
    "def now(): ...\nnow()",                                                          # local function
    "s = 'datetime.now()'",                                                           # in a string
    "# datetime.datetime.now()",                                                      # in a comment
])
def test_valid(src):
    assert run(src) == []


@pytest.mark.parametrize("src, expected", [
    ("from datetime import datetime\ndatetime.now()", [(2, 0, "CLK001")]),
    ("import datetime\ndatetime.datetime.utcnow()", [(2, 0, "CLK001")]),
    ("from datetime import datetime as dt\ndt.now()", [(2, 0, "CLK001")]),
    ("import time as t\nx = t.time()", [(2, 4, "CLK001")]),
])
def test_invalid(src, expected):
    assert run(src) == expected


def test_message_explains_fix():
    (v,) = check(ast.parse("import time\ntime.time()"))
    assert "clock.now()" in v.message
```

For larger cases keep fixture files (`tests/fixtures/valid/*.py`, `tests/fixtures/invalid/*.py`) and mark expected lines with a trailing `# expect: CLK001` comment that the test parses; it keeps expectations next to the code.

**Testing a configured rule** (Ruff banned-api, etc.): put fixture files in the rules test dir and assert on `ruff check --select TID251 --output-format json <fixture>`. Use `--isolated` plus explicit `--config` options, or a dedicated config file for the fixtures, so the project's per-file ignores don't hide hits.

## Packaging as a Flake8 plugin

```python
# tools/lint_rules/flake8_plugin.py
from tools.lint_rules.no_wall_clock import check

class WallClockChecker:
    name = "flake8-wall-clock"
    version = "0.1.0"

    def __init__(self, tree):
        self.tree = tree

    def run(self):
        for v in check(self.tree):
            yield v.line, v.col, f"{v.code} {v.message}", type(self)
```

```toml
# pyproject.toml (the package must be installed, e.g. pip install -e .)
[project.entry-points."flake8.extension"]
CLK = "tools.lint_rules.flake8_plugin:WallClockChecker"
```

The entry-point name is the code prefix; Flake8 only reports codes that start with a selected prefix. Scope by path with `per-file-ignores` in `.flake8`/`setup.cfg`. For a repo-local plugin without packaging, Flake8 also supports `[flake8:local-plugins]` with `extension = CLK = tools.lint_rules.flake8_plugin:WallClockChecker` and `paths = .`.

## Standalone checker

```python
# tools/lint_rules/__main__.py  ->  python -m tools.lint_rules app/domain
import ast, re, sys
from pathlib import Path
from tools.lint_rules.no_wall_clock import check

NOQA = re.compile(r"#\s*noqa(?::\s*([\w,\s]+))?", re.I)

def main(paths: list[str]) -> int:
    count = 0
    for p in paths:
        for f in sorted(Path(p).rglob("*.py")) if Path(p).is_dir() else [Path(p)]:
            src = f.read_text(encoding="utf-8")
            lines = src.splitlines()
            for v in check(ast.parse(src, filename=str(f))):
                m = NOQA.search(lines[v.line - 1])
                if m and (not m.group(1) or v.code in m.group(1)):
                    continue
                print(f"{f}:{v.line}:{v.col + 1}: {v.code} {v.message}")
                count += 1
    return 1 if count else 0

if __name__ == "__main__":
    sys.exit(main(sys.argv[1:] or ["."]))
```

Exit code non-zero on violations makes it usable in CI and pre-commit (`repo: local`, `language: system`, `entry: python -m tools.lint_rules`, `files: ^app/domain/`). For observe mode, run it with `|| true` or add a `--warn-only` flag that always exits 0.

## Observe mode and timing

```bash
python -m tools.lint_rules app/ > lint-observe.txt || true
time python -m tools.lint_rules app/                       # compare with the repo's normal lint time
flake8 --select CLK app/ --exit-zero --format=default      # flake8 plugin variant
```

Run over the full tree, not just the rule's scope, once — hits outside the scope tell you whether the scoping is right. Triage each hit; every false positive becomes a valid fixture.
