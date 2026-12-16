# HireLoop QA: test automation framework for a job portal

A test automation framework covering UI, API, contract, database and security tests,
plus a Claude-powered test-case generator. It tests **HireLoop**, a small job portal
(seekers search and apply, recruiters post jobs and review applicants) that's included
in this repo so the whole suite runs from a fresh clone with no external setup.

| Layer | Tooling | What it covers |
|---|---|---|
| Unit | pytest | search ranking, filters, pagination, token signing |
| API | pytest + requests | auth, jobs, editing, applications, admin stats, 422/401/403/404/409 paths |
| Security | pytest | role checks, IDOR, token tampering, account enumeration, XSS |
| Contract | Pydantic | every response matches its schema exactly |
| Database | sqlite3 | what the API stored: hashing, uniqueness, soft deletes |
| UI | Playwright (Page Object Model) | sign-up, login, search, apply, recruiter posting and shortlisting, admin view |
| Manual / exploratory | Postman + Newman | 12-request collection, 20 assertions |
| GenAI | Claude API | requirement → structured test cases + pytest skeleton |
| CI/CD | GitHub Actions + Jenkinsfile | parallel jobs, HTML/JUnit reports, traces on failure |

**126 automated tests, run in parallel in ~1 minute.**

## Quick start

```bash
make install          # venv + dependencies + Chromium
make test             # full suite in parallel → reports/report.html
make faults           # prove the suite catches injected bugs (see below)
make run              # start the app at http://127.0.0.1:8000
make seed             # add fictional sample users, jobs and applications
make admin EMAIL=you@example.com NAME="Your Name"   # create an admin account
make newman           # Postman collection against the running app
```

After `make seed`, sign in with any sample account (password `Demo@12345`):
`seeker@hireloop.test`, `recruiter@hireloop.test` (and `seeker2@`, `recruiter2@`).
Every company and person in the sample data is fictional and marked "(sample)".

### What the app does

- **Job seekers** create an account, search by keyword, city and experience, open a job's
  full posting, apply, and follow each application (applied, shortlisted, rejected).
- **Recruiters** post jobs, edit them, close them, and shortlist or reject applicants.
- **Admins** (created only with `make admin`) see live platform counts and the results of the
  last `make test` and `make faults` runs.

Run a slice: `make smoke`, `make ui`, `make api`, or `pytest -m security`.
Show the browser: `HEADED=1 make ui`, or use `pytest tests/ui --headed --slowmo 300`.

### Environment variables

Copy `.env.example` to `.env`; the Makefile loads it automatically. **Nothing is required:**
`make test` starts its own server with a temporary database. The useful ones:

| Variable | Default | Purpose |
|---|---|---|
| `BASE_URL` | empty (start a local server) | run the suite against an existing deployment |
| `HEADED` | `0` | `1` shows the browser |
| `HIRELOOP_FAULTS` | empty | inject known bugs (`all` or a comma-separated list) |
| `HIRELOOP_SECRET` | dev value | signs login tokens |
| `ANTHROPIC_API_KEY` | empty | only for `make testgen`; or run `ant auth login` once instead |

## Fault injection: proving the tests work

A green suite only means something if it fails when the code breaks. `app/faults.py` can
switch on five realistic regressions, and `make faults` runs the suite against each one:

```
Injected fault           Caught by  Description
duplicate_apply             1 tests  Same seeker can apply to the same job twice
idor_close_job              1 tests  Any recruiter can close another recruiter's job (IDOR)
pagination_off_by_one       9 tests  Search pagination skips the first result
case_sensitive_search       6 tests  Keyword search ignores results with different casing
weak_password               1 tests  Registration accepts passwords shorter than 8 characters
Fault detection: 5/5 injected bugs caught
```

CI fails if any injected bug goes undetected, so coverage can't silently erode.

## Design decisions

- **Hermetic and parallel.** Each pytest-xdist worker boots its own server and database on a
  free port. Test data is unique per test (`framework/factories.py`), so there's no shared
  state, no ordering dependency and no cleanup step.
- **Readable tests.** `framework/api_client.py` wraps HTTP calls in domain verbs
  (`seeker.client.apply(job_id)`), and fixtures give ready-made actors (`seeker`, `recruiter`, `job`).
- **Stable UI locators.** Elements are found by `data-testid`, not CSS paths, and Playwright's
  auto-waiting `expect` replaces sleeps.
- **Failures arrive with repro steps.** Every failing test's report includes each API call it made,
  and UI failures keep a screenshot and a Playwright trace (`playwright show-trace <zip>`).
- **Backend verification.** UI and API actions are checked against the database (`db` fixture).
- **Data-driven.** Negative registration cases live in `tests/data/invalid_registrations.json`;
  adding a case is a one-line change.

## GenAI test-case generation

```bash
ant auth login        # or set ANTHROPIC_API_KEY
make testgen          # docs/requirements/apply_to_job.md → docs/generated/
```

`ai/testgen.py` sends Claude the requirement **plus the app's real OpenAPI spec**, so the cases
use real endpoints and status codes. The output is validated against a Pydantic schema
(id, type, priority, steps, expected result) and written as a Markdown test-case table and a
pytest skeleton whose tests are skipped until someone implements them. Ambiguous requirements
come back as `clarification` items, not guesses. A person reviews everything before it's merged.

## Layout

```
app/            HireLoop: FastAPI API, SQLite, static UI, fault switches, cli.py (seed, admin)
framework/      API client, response schemas, data factories, DB helper, config
tests/unit      pure logic
tests/api       functional, security, contract
tests/db        data-integrity checks
tests/ui        Playwright tests + pages/ (Page Object Model)
ai/             Claude test-case generator
postman/        Postman collection (run with Newman)
scripts/        fault_check.py
docs/           TEST_PLAN.md, BUG_REPORT_SAMPLE.md, requirements/, generated/
```
