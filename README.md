# qa-test-generator

A Claude skill that turns code into well-organized test cases — **manual** (Markdown tables) and
**automated** (Pytest / Jest / Vitest / Playwright / Cypress) — and can run them and produce an
Excel report when prerequisites are supplied.

> **What this is:** a *reactive* skill for Claude Code. It activates when you ask Claude to test
> something. It does **not** run on install, trigger on merge/deploy, or act autonomously. For
> merge-triggered testing, wrap the same logic in a CI job (GitHub Action / Azure Pipeline) that
> calls the Claude API — this skill is the test-generation layer such a pipeline would call.

## What it does

When you invoke it in Claude Code on a repo, the skill makes Claude:

1. **Check prerequisites** — how the app starts (run command / URL) and credentials, to decide
   whether it can also *run* tests or only *write* them.
2. **Detect the stack** — reads `package.json`, `requirements.txt`, etc. and picks the matching
   framework (Python→Pytest, JS/TS→Jest/Vitest, UI→Playwright/Cypress).
3. **Read the code** under test (a feature, endpoint, file, or diff).
4. **Generate balanced coverage** — happy path, negative, boundary, security, UI-state — each
   case with concrete steps and a priority.
5. **Write outputs** — manual cases as Markdown tables, automated tests in a **separate, isolated
   test module that never modifies source**.
6. **Run** unit/integration always (when deps exist) and E2E when Step 0 prerequisites are met —
   real results only, never fabricated.
7. **Excel report** on request — every case with steps, expected vs actual, status, priority.

Works **feature-by-feature** — designed to be pointed at one feature at a time, not a whole repo
at once.

## Install (Claude Code)

Copy this folder into your Claude Code skills directory, or install the packaged `.skill` file
via the skills UI. Once available, invoke it by asking, e.g.:

```
Use qa-test-generator to write tests for the login flow.
```

## Repo layout

```
qa-test-generator/
├── SKILL.md                      # the skill: workflow + rules
├── references/
│   ├── frameworks.md             # framework-specific test patterns
│   └── test-categories.md        # worked examples (API, login, profile)
└── scripts/
    └── generate_excel_report.py  # results JSON -> formatted .xlsx
```

## Excel report

```bash
pip install openpyxl --break-system-packages
python scripts/generate_excel_report.py --input results.json --output test_report.xlsx
```

See the script header for the JSON schema. Produces a Summary sheet (counts, pass rate) and a
color-coded detail sheet.

## Status

v1 — design-complete, helper script tested. **Not yet validated against a real production repo.**
Expect first-run setup friction (app boot sequence, auth/MFA, selectors) on existing codebases;
budget a couple of iteration passes per feature.

## License

MIT — see [LICENSE](LICENSE).
