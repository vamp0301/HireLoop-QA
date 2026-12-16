# Requirement: Apply to a job

**As a** job seeker **I want to** apply to an open job **so that** the recruiter can review my profile.

## Acceptance criteria
1. Only logged-in users with the `seeker` role can apply. Recruiters get 403, anonymous users get 401.
2. A seeker can apply to a job only once. A second attempt returns 409 and creates no new record.
3. Applying to a closed job returns 400; applying to a non-existent job returns 404.
4. A new application has status `applied`.
5. The seeker sees the application under "My applications", newest first, with job title and company.
6. The recruiter who owns the job sees the applicant's name and email in the applicant list.
   Other recruiters get 403.
7. The owning recruiter can move an application to `shortlisted` or `rejected`; any other value is rejected.
