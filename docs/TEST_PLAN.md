# Test Plan: HireLoop v1.0

## 1. Scope
**In scope:** registration and login, job posting and closing, job search (keyword, location,
experience, pagination, ranking), applying, applicant review, role-based access.
**Out of scope:** load testing, email notifications, resume upload (not built in v1.0).

## 2. Approach
The suite follows the test pyramid: most checks run at the unit and API level, where they're
fast and stable, and a smaller set of UI tests covers the critical user journeys.

| Level | Type | Techniques |
|---|---|---|
| Unit | Functional | equivalence partitioning, boundary values (experience band, page counts) |
| API | Functional, negative | status codes, validation errors, state changes |
| API | Security | authentication, RBAC, IDOR, token tampering, account enumeration |
| API | Contract | strict schema validation of every response type |
| DB | Data integrity | stored values, constraints, orphan checks |
| UI | End-to-end | critical user journeys, XSS rendering check |
| All | Regression | fault injection proves each known bug class is caught |

## 3. Entry and exit criteria
- **Entry:** build deploys and `/health` returns 200.
- **Exit:** all P0/P1 tests pass, every injected fault is detected, no open P0/P1 defects.

## 4. Traceability (requirement → tests)

| Requirement | Tests |
|---|---|
| Users register with a unique email and an 8+ character password | `test_auth.py`: duplicate, boundary, data-driven invalid cases |
| Only seekers apply; only recruiters post | `test_authorization.py` |
| A seeker applies to a job once | `test_cannot_apply_twice`, `test_one_row_per_application` |
| Closed jobs can't be applied to and are hidden from search | `test_cannot_apply_to_closed_job`, `test_closed_job_hidden_from_search` |
| Recruiters manage only their own jobs | `test_recruiter_cannot_*` (IDOR) |
| Search is case-insensitive and ranks title matches first | `test_search.py`, `test_jobs.py` |
| Pagination returns every result exactly once | `test_pages_cover_every_result_exactly_once`, UI `test_pagination` |

## 5. Priorities
- **P0 (smoke, every commit):** login, search, apply, full hiring flow, IDOR on job close.
- **P1 (regression, every PR):** all negative, security, contract and DB checks.
- **P2:** edge cases (special-character skills, page past the end).

## 6. Environments
Local and CI run against a fresh, isolated instance per worker. Set `BASE_URL` to run the
same suite against staging.

## 7. Risks
| Risk | Mitigation |
|---|---|
| Flaky UI tests | `data-testid` locators, auto-waiting assertions, traces on failure |
| Tests interfering with each other | unique data per test, separate database per worker |
| Coverage quietly eroding | fault-injection gate in CI |
