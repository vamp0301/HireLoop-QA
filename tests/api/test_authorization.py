"""Role-based access control and IDOR checks: users must not act on other users' resources."""
import pytest

from framework.factories import job_payload

pytestmark = [pytest.mark.api, pytest.mark.security]


def test_seeker_cannot_post_job(seeker):
    assert seeker.client.create_job(**job_payload()).status_code == 403


def test_recruiter_cannot_apply(recruiter, job):
    assert recruiter.client.apply(job["id"]).status_code == 403


def test_anonymous_cannot_post_or_apply(api, job):
    assert api.create_job(**job_payload()).status_code == 401
    assert api.apply(job["id"]).status_code == 401


@pytest.mark.smoke
def test_recruiter_cannot_close_another_recruiters_job(make_user, make_job):
    owner, intruder = make_user("recruiter"), make_user("recruiter")
    job = make_job(owner=owner)
    assert intruder.client.close_job(job["id"]).status_code == 403
    assert owner.client.get(f"/api/jobs/{job['id']}").json()["is_active"] is True


def test_recruiter_cannot_view_another_recruiters_applicants(make_user, make_job, seeker):
    owner, intruder = make_user("recruiter"), make_user("recruiter")
    job = make_job(owner=owner)
    seeker.client.apply(job["id"])
    assert intruder.client.get(f"/api/jobs/{job['id']}/applicants").status_code == 403


def test_recruiter_cannot_change_status_on_another_recruiters_application(make_user, make_job, seeker):
    owner, intruder = make_user("recruiter"), make_user("recruiter")
    app_id = seeker.client.apply(make_job(owner=owner)["id"]).json()["id"]
    resp = intruder.client.patch(f"/api/applications/{app_id}", json={"status": "rejected"})
    assert resp.status_code == 403


def test_seeker_sees_only_own_applications(make_user, job):
    alice, bob = make_user("seeker"), make_user("seeker")
    alice.client.apply(job["id"])
    assert bob.client.get("/api/me/applications").json() == []
