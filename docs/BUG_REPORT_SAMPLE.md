# BUG-014: Recruiter can close another recruiter's job (IDOR)

| Field | Value |
|---|---|
| Severity | Critical (security) |
| Priority | P0 |
| Component | Jobs API: `PATCH /api/jobs/{id}/close` |
| Build | reproduced with `HIRELOOP_FAULTS=idor_close_job` |
| Found by | `tests/api/test_authorization.py::test_recruiter_cannot_close_another_recruiters_job` |

## Summary
Any logged-in recruiter can close a job posted by a different recruiter by sending that
job's id. The job disappears from search for every seeker.

## Steps to reproduce
1. Register recruiter A and recruiter B, then log in as each.
2. As A: `POST /api/jobs` with a valid body. Note the returned `id` (e.g. 42).
3. As B: `PATCH /api/jobs/42/close`.

## Expected
`403 {"detail": "not your job"}`. Job 42 stays active.

## Actual
`200`, with `is_active: false` in the response. Job 42 no longer appears in `GET /api/jobs`.

## Impact
A competitor could take down every listing on the platform by looping over job ids.

## Root cause
The close handler checks the caller's **role** (recruiter) but not **ownership**
(`job.recruiter_id == user.id`).

## Fix and regression guard
Restore the ownership check. The test linked above stays in the P0 smoke suite.
