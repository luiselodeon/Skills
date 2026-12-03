# ESLint custom rules (JS/TS)

Targets ESLint 9 flat config (`eslint.config.js|mjs|cjs`). Notes for ESLint 8 / `.eslintrc` are at the end.

## Contents
- Before writing a rule: config-only options
- Layout
- Rule skeleton
- Wiring the local plugin
- Tests with RuleTester
- Selectors, scope and aliases
- Fixes and suggestions
- TypeScript and type-aware rules
- Observe mode and timing
- ESLint 8 / eslintrc

## Before writing a rule: config-only options

Many invariants need only configuration, scoped with `files`:

```js
// eslint.config.js
export default [
  {
    files: ["src/domain/**/*.{js,ts}"],
    rules: {
      "no-restricted-imports": ["error", {
        patterns: [{
          group: ["**/infra/**", "@app/infra*"],
          message: "Domain code must not depend on infrastructure. Define a port interface in src/domain/ports and inject the adapter.",
        }],
      }],
      "no-restricted-syntax": ["error", {
        selector: "CallExpression[callee.object.name='Date'][callee.property.name='now']",
        message: "Domain code must not read the wall clock. Take a Clock and call clock.now().",
      }],
    },
  },
];
```

`no-restricted-syntax` accepts any [esquery selector](https://eslint.org/docs/latest/extend/selectors), so it covers many "ban this shape" cases. It can't track aliases, scope, or state, and it can't fix; when you need those, write a rule.

## Layout

```
eslint-rules/                      # or tools/lint-rules/, follow the repo
  index.js                         # the plugin object
  rules/no-interval-without-cleanup.js
  tests/no-interval-without-cleanup.test.js
  docs/no-interval-without-cleanup.md
```

Match the repo's module system (ESM if `"type": "module"` or the config is `.mjs`).

## Rule skeleton

```js
// eslint-rules/rules/no-interval-without-cleanup.js
/** @type {import('eslint').Rule.RuleModule} */
export default {
  meta: {
    type: "problem",                 // "problem" | "suggestion" | "layout"
    docs: {
      description: "Require useEffect callbacks that start an interval to clear it in a cleanup function",
      url: "https://github.com/acme/app/blob/main/eslint-rules/docs/no-interval-without-cleanup.md",
    },
    messages: {
      missingCleanup:
        "setInterval() inside useEffect without a cleanup. The interval keeps running after unmount, leaking timers and updating stale state. Store the id and return () => clearInterval(id) from the effect.",
    },
    schema: [],                      // JSON schema for options; [] means "no options"
    // fixable: "code",              // only if you call fixer in report()
    // hasSuggestions: true,         // only if you report suggest: [...]
  },
  create(context) {
    const sourceCode = context.sourceCode;
    return {
      "CallExpression[callee.name='useEffect']"(node) {
        // ...inspect node.arguments[0]...
        // context.report({ node: intervalCall, messageId: "missingCleanup" });
      },
    };
  },
};
```

Key APIs (ESLint 9): `context.sourceCode` (not `getSourceCode()`), `sourceCode.getScope(node)` (not `context.getScope()`), `context.options`, `context.filename`, `sourceCode.getText(node)`, `sourceCode.getCommentsInside(node)`.

Report on the most specific node (the offending call, not the whole function) so the line/column point at what to change.

## Wiring the local plugin

```js
// eslint-rules/index.js
import noIntervalWithoutCleanup from "./rules/no-interval-without-cleanup.js";
export default {
  meta: { name: "eslint-plugin-local" },
  rules: { "no-interval-without-cleanup": noIntervalWithoutCleanup },
};

// eslint.config.js
import local from "./eslint-rules/index.js";
export default [
  // ...existing config...
  {
    files: ["src/**/*.{js,jsx,ts,tsx}"],
    plugins: { local },
    rules: { "local/no-interval-without-cleanup": "warn" },   // warn until calibrated
  },
];
```

No npm publishing or `eslint-plugin-*` package is needed for a repo-local plugin.

## Tests with RuleTester

RuleTester ships with ESLint. It uses global `describe`/`it` if present (Mocha, Vitest with globals, Jest); otherwise wire it to `node:test`:

```js
// eslint-rules/tests/no-interval-without-cleanup.test.js
import { RuleTester } from "eslint";
import { describe, it } from "node:test";
import rule from "../rules/no-interval-without-cleanup.js";

RuleTester.describe = describe;
RuleTester.it = it;
RuleTester.itOnly = it.only;

const ruleTester = new RuleTester({
  languageOptions: {
    ecmaVersion: "latest",
    sourceType: "module",
    parserOptions: { ecmaFeatures: { jsx: true } },
  },
});

ruleTester.run("no-interval-without-cleanup", rule, {
  valid: [
    // correct pattern
    `useEffect(() => { const id = setInterval(tick, 1000); return () => clearInterval(id); }, []);`,
    // look-alike: interval outside an effect
    `const id = setInterval(tick, 1000);`,
    // look-alike: a local function named setInterval
    { code: `function setInterval() {} useEffect(() => { setInterval(); }, []);`, name: "shadowed setInterval" },
  ],
  invalid: [
    {
      code: `useEffect(() => {\n  setInterval(tick, 1000);\n}, []);`,
      errors: [{ messageId: "missingCleanup", line: 2, column: 3 }],
      output: null,          // asserts that no autofix is applied
    },
  ],
});
```

Run with `node --test eslint-rules/tests/` (or the repo's test runner). Give non-obvious cases a `name` so failures are readable. Assert `output` on every invalid case: the fixed code when the rule fixes, `null` when it must not. For suggestions assert `suggestions: [{ messageId, output }]`.

Need a parser (TypeScript)? Add `languageOptions: { parser: tsParser }` with `import tsParser from "@typescript-eslint/parser"`, or use `RuleTester` from `@typescript-eslint/rule-tester` for type-aware rules.

## Selectors, scope and aliases

- Use selectors in the visitor key to keep the rule narrow: `"CallExpression[callee.type='MemberExpression'][callee.property.name='query']"`, `"ImportDeclaration[source.value=/^@app\\/infra/]"`, `":function > BlockStatement > ReturnStatement"`, `"CallExpression:exit"`.
- Resolve names via scope instead of comparing text, so shadowed or locally declared names don't match:

```js
function isGlobalSetInterval(node, sourceCode) {
  if (node.callee.type !== "Identifier" || node.callee.name !== "setInterval") return false;
  const ref = sourceCode.getScope(node).references.find(r => r.identifier === node.callee);
  return !ref?.resolved || ref.resolved.scope.type === "global"; // unresolved = global
}
```

- Track imports to catch aliases: on `ImportDeclaration` record `local.name` for each specifier whose `imported.name` you care about (and namespace imports), then check calls against that map. Also consider `window.setInterval` / `globalThis.setInterval` member forms if relevant.
- Need state across nodes? Keep it in closures inside `create()` (per-file), push/pop on `:function` / `:function:exit` for function-level stacks. Never use module-level mutable state.

## Fixes and suggestions

```js
context.report({
  node,
  messageId: "useClock",
  fix: fixer => fixer.replaceText(node, "clock.now()"),          // requires meta.fixable: "code"
});

context.report({
  node,
  messageId: "missingCleanup",
  suggest: [{                                                      // requires meta.hasSuggestions: true
    messageId: "addCleanup",                                        // must exist in meta.messages
    fix: fixer => fixer.insertTextAfter(lastStatement, "\nreturn () => clearInterval(id);"),
  }],
});
```

Use `fix` only when the rewrite is always correct; a fix runs on `eslint --fix` unattended. Fixes must not overlap and should touch the smallest range. Anything that needs judgement (naming a variable, adding an import that might collide, changing control flow) is a suggestion or nothing.

## TypeScript and type-aware rules

For rules that need types (e.g. "a Promise-returning call is not awaited"), use `@typescript-eslint/utils`' `ESLintUtils.RuleCreator` and `parserServices.getTypeAtLocation(node)`. Type-aware rules are much slower (they need the TS program); check that `@typescript-eslint/no-floating-promises` and similar existing rules don't already cover the case first.

## Observe mode and timing

```bash
# whole repo, rule forced to warn, machine-readable
npx eslint . --rule '{"local/no-interval-without-cleanup": "warn"}' -f json -o lint-observe.json
# per-rule timing (top rules by time)
TIMING=1 npx eslint .
```

In PowerShell set `$env:TIMING=1` first. Summarize `lint-observe.json` by file and triage each message. Use `--max-warnings 0` in CI only once you're ready to enforce.

## ESLint 8 / eslintrc

Rules have the same shape, but: `context.getSourceCode()` / `context.getScope()`; local rules are loaded with `--rulesdir` (deprecated) or `eslint-plugin-local-rules` / a `file:` dependency; RuleTester takes `{ parserOptions, parser }` instead of `languageOptions`. If the repo is on ESLint 8, follow its existing conventions rather than migrating config as a side effect.
