---
name: qa-test-generator
description: >
  Generate, organize, and (where possible) run test cases for a codebase. Use this skill
  whenever the user asks to create test cases, write tests, "act as a tester", QA a feature,
  validate an API/endpoint/login/form/component, generate a test plan, produce test coverage,
  or build automated tests (Pytest, Jest, Vitest, Playwright, Cypress). Also use it when the
  user wants a test report in Excel, wants to know what test cases a feature needs, or asks to
  run existing unit/integration tests and summarize results. Trigger this even if the user only
  describes a feature and asks "what should I test here" — that is a coverage request. The skill
  detects the project's stack first, then writes framework-correct tests; it produces manual
  test cases as Markdown tables and automation tests in the matched framework.
---

# QA Test Generator

This skill turns code and/or specs into well-organized test cases — both **manual**
(Markdown tables, human-runnable) and **automated** (framework-correct test files). It can
also **run** unit/integration tests when the environment allows, and produce an **Excel
report** of results.

## Honest scope (read this first, set expectations)

| Capability | Supported? | Notes |
|---|---|---|
| Generate manual test cases | ✅ Always | Markdown tables, organized by category |
| Generate automation test files | ✅ Always | In the framework the repo actually uses |
| Run unit/integration tests | ⚠️ Conditional | When deps are installed and a runner exists |
| Run UI/E2E tests | ⚠️ Conditional | **Only when prerequisites are supplied**: a way to start the app (run command or live URL) AND credentials/test data. See Step 0. If missing, generate files and ask for them — do not fabricate a run. |
| Excel report of results | ✅ On request | Via `scripts/generate_excel_report.py` |

**Never promise to "trigger on merge/deploy."** This skill runs only when a person invokes
Claude. Merge-triggered testing is a CI integration (GitHub Action / Azure Pipeline) calling
the Claude API — this skill produces the test files that pipeline would run.

**E2E execution is possible but gated.** It requires the user to provide runtime + auth (Step
0). Never claim a UI/E2E run happened without actually executing it against a reachable app.

## Workflow

Follow these steps in order. Do not skip detection — generating tests for the wrong framework
is the single most common failure.

### Step 0 — Prerequisite check (decides what can RUN, not just generate)

Before generating, determine what level of execution is possible. Check, and ask the user for
anything missing that they want to run:

- **Run command or live URL** — how does the app start? (`npm run dev`, `docker compose up`, an
  already-running `http://localhost:3000`, or a path the user gives). Without this, UI/E2E can
  be *written* but not *run*.
- **Credentials / test login** — most flows need auth. Ask for test-account credentials or a
  fixture/seed. Read them from env vars or a `.env.test`; **never hardcode secrets into test
  files** — reference `process.env.*` / `os.environ` and list required vars at the top of each file.
- **Test data / seed** — does running the suite need seeded records (a known user, a known order)?
- **Dependencies installed** — for unit/integration runs, confirm the runner exists.

Outcome of Step 0, state it explicitly to the user:
- All prereqs present → generate **and run** the matching suites, capture real results.
- Prereqs missing → generate everything, run what you can (e.g. unit tests), and clearly list
  what you'd need to run the rest. Do **not** fabricate results for suites you couldn't run.

### Step 1 — Establish what's under test

Figure out the target from the user's request:
- A whole repo / module → broad coverage of its public surface
- A specific feature, endpoint, component, or file → focused coverage
- A diff / PR / recently changed files → coverage of what changed (use `git diff` if available)
- A spec or description with no code yet → spec-driven cases (manual + scaffolded automation)

If the target is ambiguous, ask **one** focused question. Otherwise proceed.

**Work feature-by-feature on existing/large codebases.** Do not attempt to test a whole mature
repo in one pass — it produces an enormous, unreviewable dump and low-quality cases. If the user
points the skill at a large repo or says "test everything", steer them to one feature at a time
("Let's start with one — login, checkout, profile? I'll do that feature fully, then the next").
Generate complete, high-quality coverage for one feature, let the user review, then move on.

### Step 2 — Detect the stack (do not skip)

Inspect the repo to decide language + frameworks. Look for, in order:
- `package.json` → JS/TS. Check `devDependencies`/`scripts` for `jest`, `vitest`, `cypress`,
  `playwright`, `@playwright/test`. Whatever is present wins.
- `pyproject.toml` / `requirements.txt` / `setup.cfg` → Python. Check for `pytest`.
- `pom.xml` / `build.gradle` → Java (out of primary scope; generate JUnit-style manual cases
  and tell the user automation support is best-effort).

Decision table for automation framework:

| Detected | Unit/Integration | UI / E2E |
|---|---|---|
| Python | Pytest | Playwright (Python) if installed, else generate + note setup |
| JS/TS with Jest | Jest | Cypress or Playwright (whichever is installed; default Playwright) |
| JS/TS with Vitest | Vitest | same as above |
| Nothing detected | Ask the user, or default per language (Pytest / Jest) and state the assumption |

State the detected stack and chosen frameworks to the user in one line before generating.
Then read **`references/frameworks.md`** for the framework-specific patterns and idioms.

### Step 3 — Read the code and model the behavior

For each unit under test, identify: inputs and their types/constraints, outputs and response
shapes, side effects (DB writes, external calls), auth requirements, error paths, and state
transitions (loading/empty/error/success for UI). You cannot write good negative or boundary
tests without this — read the actual code, don't guess from names.

### Step 4 — Generate test cases by category

Generate **every meaningfully distinct case you can identify** for the surface under test — be
comprehensive, not minimal. But "comprehensive" means distinct coverage, **not padding**: do
not inflate the count with near-duplicate cases that exercise the same path. Each case must add
coverage. Organize into these categories, and **lead with Happy path at real parity** — positive
cases are not an afterthought; a feature with eight negatives and one positive is unbalanced:

1. **Happy path** — valid, expected use (cover EACH valid variation: each role, each valid
   input shape, each successful state — not just one token "it works" case)
2. **Negative** — invalid input, missing fields, wrong types, unauthorized
3. **Boundary** — empty, max length, zero, off-by-one, large payloads
4. **Security** — injection-style input, authz checks, token expiry, IDOR on resource access
5. **UI state** (frontend only) — loading, empty, error, success, validation messages, a11y/tab order

Assign every case a `priority` (High/Medium/Low) so the suite can be triaged — generating 200
cases is useless if no one knows which 30 are critical. Read **`references/test-categories.md`**
for worked examples so cases are specific, not boilerplate.

### Step 5 — Emit outputs

**Isolation rule (non-negotiable):** never modify, refactor, or reformat application source.
Tests live in a **separate, self-contained test module** — the repo's existing test dir, or a
new dedicated one (`tests/`, `__tests__/`, `e2e/`, `cypress/e2e/`) that mirrors the source
layout without touching it. Add test dependencies/config in isolation; if a new config file is
needed (e.g. `playwright.config.ts`), create it without altering existing build config beyond
what's strictly required, and tell the user what you added.

**Manual test cases** — Markdown table, one table per feature/category group. Include a Happy
table for every feature, not only negatives:

```markdown
### Login — Happy path

| ID | Title | Preconditions | Steps | Test Data | Expected Result | Priority |
|----|-------|---------------|-------|-----------|-----------------|----------|
| LOGIN-H-01 | Valid login redirects to dashboard | Active user exists | 1. Go to /login 2. Enter valid email 3. Enter valid password 4. Submit | valid@x.com / correcthorse | Session created; redirect to /dashboard; 200 | High |
```

ID convention: `<FEATURE>-<CATEGORY>-<NN>` where category ∈ {H, N, B, S, U}. Keep IDs stable so
they map across manual ↔ automation ↔ Excel report. **Every case carries its Steps** — both in
the manual table and (as the run record) in the Excel report.

**Automation tests** — real, runnable files in the matched framework, mirroring the same IDs in
test names so manual ↔ automated ↔ report stay traceable. Follow `references/frameworks.md`.

### Step 6 — Run

**Unit/integration:** run via the repo's own command (`pytest`, `npm test`, `npx vitest run`)
when deps are installed. Capture pass/fail and failure messages.

**UI/E2E:** run **only if Step 0 prerequisites are satisfied** (app reachable via run command or
URL, credentials available). If so: start/confirm the app, then execute (`npx playwright test`,
`npx cypress run`) against it and capture results. If prerequisites are missing, do not run —
state exactly what's needed (e.g. "provide TEST_EMAIL/TEST_PASSWORD and confirm the app runs at
a URL") and leave those cases as "Not Run". **Never fabricate a run or invent passing results.**

### Step 7 — Excel report (on request)

When the user wants an Excel report, build a structured results object and call:

```bash
python scripts/generate_excel_report.py --input results.json --output test_report.xlsx
```

The script expects a JSON array of test records and produces a formatted workbook (summary
sheet + detail sheet, color-coded status). See the script's header for the exact schema. The
report works for both *generated* cases (status "Not Run") and *executed* cases (Pass/Fail with
actual results). If the `xlsx` skill is available in the environment, prefer its conventions for
richer formatting; otherwise this script is self-contained (uses `openpyxl`).

## Anti-patterns (do not do these)

- ❌ Writing tests for a framework the repo doesn't use because the user listed it once.
- ❌ Lopsided coverage — many negatives, one token positive. Cover happy paths at real parity.
- ❌ Padding the count with near-duplicate cases to look "comprehensive".
- ❌ Modifying, refactoring, or reformatting application source. Tests stay in an isolated module.
- ❌ Hardcoding credentials/secrets into test files instead of reading from env.
- ❌ Producing vague steps ("test the login") instead of concrete, data-bearing steps.
- ❌ Claiming tests passed without executing them — especially E2E without Step 0 prereqs.
- ❌ Promising to trigger automatically on merge.
- ❌ One giant undifferentiated list instead of category-organized, priority-tagged coverage.
