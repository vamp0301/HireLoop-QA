# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

- **Job seekers** search open roles by keyword, location and years of experience, read a job,
  apply, and track each application's status (applied, shortlisted, rejected).
- **Recruiters** post jobs, edit and close their own postings, review applicants, and move
  each application to shortlisted or rejected.
- **Admins** (created only from the command line) see platform statistics and the latest
  test-run and fault-injection results.
- **Reviewers of the project**: interviewers and engineers judging the SDET work. They use the
  app as a believable job portal and then read the tests behind it.

## Product Purpose

HireLoop is a working job portal built as the system under test for an SDET portfolio project.
It has to behave like a real product so the automation around it (UI, API, database, security,
fault injection) means something. Success: a reviewer can sign in, apply, post a job and
review applicants without hitting a rough edge, and every feature is covered by tests.

## Positioning

A job portal whose quality is proven, not claimed: the same repository holds 100+ automated
tests and a fault-injection check showing the tests catch real regressions.

## Operating Context

- Runs locally (`make run`) or in CI. SQLite database, FastAPI backend, static HTML/JS frontend.
- UI elements carry `data-testid` hooks used by the Playwright suite; they are part of the contract.
- Demo data comes only from an explicit seed command and is clearly fictional.

## Capabilities and Constraints

- Roles: seeker, recruiter, admin. Recruiters act only on their own jobs and applicants.
- Search: keyword relevance ranking, location and experience filters, pagination.
- One application per seeker per job.
- Existing API endpoints, business rules and the fault-injection switches must keep working.
- The database is not encrypted at rest; passwords are hashed. Do not claim otherwise.
- The AI test generator is optional; nothing requires an Anthropic API key.

## Brand Commitments

- Name: HireLoop, shown as a plain text wordmark (no logo exists).
- Binding visual constraint from the owner: navy, white and indigo accents; calm SaaS feel in the
  spirit of Linear, Stripe and Vercel; no heavy gradients or decorative animation.
- Standing preference (chosen Dec 2026): the category-standard SaaS layout played straight,
  at the polish level of Linear, Stripe and Vercel; no signature visual concept on top.

## Evidence on Hand

- Real: the feature set above, the automated test suite, fault-injection results, test reports.
- Absent and never to be invented: user counts, hiring statistics, testimonials, partner or
  company logos, press. Sample companies in seed data are fictional and labelled as sample data.

## Product Principles

1. Behave like a real product; label demo material as demo.
2. Every feature is testable: stable `data-testid` hooks, predictable states.
3. Users only ever see and change what they own.
4. Show real data from the running app, never invented numbers.

## Accessibility & Inclusion

WCAG 2.2 AA contrast, full keyboard operation with visible focus, labelled form fields,
announced errors and status messages.
