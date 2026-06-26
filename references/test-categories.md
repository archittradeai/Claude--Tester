# Test Categories — Worked Examples

Use these as templates for *how specific* generated cases should be. Coverage is proportional
to the feature; these show the shape and depth expected, not a fixed count.

## Category taxonomy

| Code | Category | What it covers |
|------|----------|----------------|
| H | Happy path | Valid, expected use |
| N | Negative | Invalid input, missing fields, wrong types, unauthorized |
| B | Boundary | Empty, max length, zero, off-by-one, large payloads |
| S | Security | Injection, authz, token expiry, IDOR, rate limiting |
| U | UI state | Loading, empty, error, success, validation msgs, a11y |

---

## Example A — API validation (generic POST endpoint)

Surface: a `POST /api/resource` that accepts a JSON body, requires auth, writes to a DB.

- **H**: valid payload + valid token → 201, correct response schema, resource persisted
- **N**: missing required field → 422 with field error; wrong type for a field → 422;
  no auth token → 401; valid token but insufficient role → 403
- **B**: empty body → 422; string field at max length → 201; one over max → 422;
  very large payload → 413 or graceful handling
- **S**: SQL/NoSQL-injection string in a field → stored/escaped safely, no error leak;
  another user's token cannot create under someone else's ID (IDOR); expired token → 401
- Schema check: response always matches documented shape (status, content-type, fields)

~10–14 cases for a typical endpoint. More if it has many fields or complex authz.

---

## Example B — Login

- **H**: LOGIN-H-01 valid credentials → success + session/token + redirect
- **N**: wrong password → error, no session; unknown user → same generic error (don't leak
  which field was wrong); empty email; empty password; both empty
- **B**: email at max length; whitespace-only password; unicode/emoji in fields
- **S**: SQL-injection in email field doesn't authenticate; brute force → lockout/rate limit
  after N attempts; password never appears in logs/responses; token expiry rejected
- **U**: inline validation on blur; error banner on failed login; password masked with reveal
  toggle; loading state on submit; disabled submit while pending; tab order email→password→submit

~15–20 cases across both layers (API + UI).

---

## Example C — View profile

- **H**: authenticated user sees own profile with correct data
- **N**: unauthenticated request → redirect to login / 401; request for a profile that doesn't
  exist → 404
- **B**: profile with empty optional fields renders without breaking; very long name/bio truncates
  or wraps correctly
- **S**: user A cannot view user B's private profile by changing the ID in the URL (IDOR — this
  is the critical one and is frequently missed); sensitive fields (email, phone) only shown to owner
- **U**: loading skeleton while fetching; error state if fetch fails; empty state if profile
  incomplete; avatar fallback when no image

~10–14 cases.

---

## Guidance

- The **IDOR / authz** cases (S) are the highest-value and most-often-omitted. Always include
  them for anything that reads or writes user-scoped data.
- For frontend, the **non-happy UI states** (loading/empty/error) are where real bugs live —
  don't only test the success render.
- Map every manual case to an automation case by ID where automation is feasible; some manual
  cases (e.g. visual/a11y judgment) stay manual, and that's fine — mark them "Manual only".
