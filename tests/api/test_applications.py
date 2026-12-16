"""Applying to jobs and the recruiter review workflow (end-to-end over the API)."""
import pytest

pytestmark = pytest.mark.api


@pytest.mark.smoke
def test_full_hiring_flow(seeker, recruiter, make_job):
    job = make_job(owner=recruiter)

    applied = seeker.client.apply(job["id"])
    assert applied.status_code == 201
    app_id = applied.json()["id"]

    applicants = recruiter.client.get(f"/api/jobs/{job['id']}/applicants").json()
    assert [a["email"] for a in applicants] == [seeker.email]

    shortlisted = recruiter.client.patch(f"/api/applications/{app_id}", json={"status": "shortlisted"})
    assert shortlisted.status_code == 200

    mine = seeker.client.get("/api/me/applications").json()
    assert [(a["job_id"], a["status"]) for a in mine] == [(job["id"], "shortlisted")]


def test_cannot_apply_twice(seeker, job):
    assert seeker.client.apply(job["id"]).status_code == 201
    assert seeker.client.apply(job["id"]).status_code == 409


def test_cannot_apply_to_closed_job(seeker, recruiter, job):
    recruiter.client.close_job(job["id"])
    assert seeker.client.apply(job["id"]).status_code == 400


def test_cannot_apply_to_missing_job(seeker):
    assert seeker.client.apply(999999).status_code == 404


def test_invalid_status_rejected(seeker, recruiter, job):
    app_id = seeker.client.apply(job["id"]).json()["id"]
    resp = recruiter.client.patch(f"/api/applications/{app_id}", json={"status": "hired!!"})
    assert resp.status_code == 422


def test_applications_listed_newest_first(seeker, make_job):
    first, second = make_job(), make_job()
    seeker.client.apply(first["id"])
    seeker.client.apply(second["id"])
    mine = seeker.client.get("/api/me/applications").json()
    assert [a["job_id"] for a in mine] == [second["id"], first["id"]]
