# Framework Patterns

Read the section for the framework chosen in Step 2. Match the repo's existing conventions
(file location, naming, fixtures) over the generic examples here.

## Table of contents
- [Pytest](#pytest)
- [Jest / Vitest](#jest--vitest)
- [Playwright](#playwright)
- [Cypress](#cypress)

---

## Pytest

Location: `tests/` mirroring source layout. Files `test_*.py`. Use fixtures for setup,
`parametrize` for boundary/negative sets, and `pytest.mark` for categories.

```python
import pytest

# Happy path — cover EACH valid variation, not just one
@pytest.mark.parametrize("email,password", [
    ("admin@x.com",   "correcthorse"),   # LOGIN-H-01 admin role logs in
    ("member@x.com",  "correcthorse"),   # LOGIN-H-02 member role logs in
])
def test_login_succeeds(client, email, password):
    resp = client.post("/api/login", json={"email": email, "password": password})
    assert resp.status_code == 200
    assert "token" in resp.json()            # assert response schema, not just status

# Negative / boundary
@pytest.mark.parametrize("email,password,expected_status", [
    ("valid@x.com", "wrongpass",   401),    # LOGIN-N-01 wrong password
    ("missing@x.com", "whatever",  401),    # LOGIN-N-02 unknown user
    ("",            "correcthorse", 422),   # LOGIN-B-01 empty email
])
def test_login_rejects_invalid(client, email, password, expected_status):
    resp = client.post("/api/login", json={"email": email, "password": password})
    assert resp.status_code == expected_status

# LOGIN-S-01 : injection-style input must not authenticate
def test_login_rejects_sql_injection(client):
    resp = client.post("/api/login", json={"email": "' OR '1'='1", "password": "x"})
    assert resp.status_code in (401, 422)
```

Conventions: assert on status codes AND response schema; use a `client` fixture (FastAPI
`TestClient` / Flask test client / Django `APIClient`) detected from the repo; mock external
calls with `monkeypatch` or `unittest.mock`.

For Playwright-Python (UI), see the Playwright section — same idioms, Python API.

---

## Jest / Vitest

Detect which: `jest` in deps → Jest; `vitest` → Vitest. APIs are nearly identical
(`describe`/`it`/`expect`). Vitest imports from `vitest`; Jest globals are ambient.

Location: `__tests__/` or `*.test.ts` next to source. Use `describe` per feature, `it` per case.

```ts
import { describe, it, expect, vi } from 'vitest' // omit for Jest (globals)
import { validateLogin } from '../auth'

describe('login validation', () => {
  // Happy — each valid variation
  it('LOGIN-H-01: accepts valid admin credentials', async () => {
    await expect(validateLogin('admin@x.com', 'correcthorse')).resolves.toMatchObject({ ok: true, role: 'admin' })
  })
  it('LOGIN-H-02: accepts valid member credentials', async () => {
    await expect(validateLogin('member@x.com', 'correcthorse')).resolves.toMatchObject({ ok: true, role: 'member' })
  })
  // Negative / boundary
  it('LOGIN-N-01: rejects wrong password', async () => {
    await expect(validateLogin('valid@x.com', 'wrong')).resolves.toMatchObject({ ok: false, code: 401 })
  })
  it('LOGIN-B-01: rejects empty email', async () => {
    await expect(validateLogin('', 'x')).resolves.toMatchObject({ ok: false, code: 422 })
  })
})
```

Conventions: mock network with the repo's tooling (`vi.mock` / `jest.mock`, or MSW if present);
test pure logic directly; for React component logic use Testing Library if installed.

---

## Playwright

Location: `e2e/` or `tests/` per `playwright.config`. Real browser, real app — requires a
running app URL (`baseURL` in config or env). Generate these even when they can't run here.

```ts
import { test, expect } from '@playwright/test'

test.describe('Login page', () => {
  test('LOGIN-H-01: successful login redirects to dashboard', async ({ page }) => {
    await page.goto('/login')
    await page.getByLabel('Email').fill(process.env.TEST_EMAIL!)
    await page.getByLabel('Password').fill(process.env.TEST_PASSWORD!)
    await page.getByRole('button', { name: /sign in/i }).click()
    await expect(page).toHaveURL(/dashboard/)
  })

  test('LOGIN-U-01: shows error on wrong password', async ({ page }) => {
    await page.goto('/login')
    await page.getByLabel('Email').fill('valid@x.com')
    await page.getByLabel('Password').fill('wrongpass')
    await page.getByRole('button', { name: /sign in/i }).click()
    await expect(page.getByText(/invalid credentials/i)).toBeVisible()
  })
})
```

Conventions: select by role/label (resilient) not CSS where possible; pull credentials/URLs
from env, never hardcode; note required env vars in a comment at the top of the file.

---

## Cypress

Location: `cypress/e2e/*.cy.ts`. Same live-app requirement as Playwright.

```ts
describe('Login page', () => {
  it('LOGIN-H-01: successful login redirects to dashboard', () => {
    cy.visit('/login')
    cy.get('[name=email]').type(Cypress.env('TEST_EMAIL'))
    cy.get('[name=password]').type(Cypress.env('TEST_PASSWORD'), { log: false })
    cy.contains('button', /sign in/i).click()
    cy.url().should('include', '/dashboard')
  })

  it('LOGIN-U-01: shows error on wrong password', () => {
    cy.visit('/login')
    cy.get('[name=email]').type('valid@x.com')
    cy.get('[name=password]').type('wrongpass')
    cy.contains('button', /sign in/i).click()
    cy.contains(/invalid credentials/i).should('be.visible')
  })
})
```

Conventions: `cy.env()` for secrets; custom commands (`cy.login()`) for repeated flows;
intercept network with `cy.intercept()` for deterministic UI-state tests.
