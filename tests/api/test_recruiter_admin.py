"""Recruiter job management (edit, my jobs) and the admin statistics endpoint."""
import pytest

from framework.factories import job_payload, unique_word, user_payload
from framework.schemas import AdminStatsOut, JobOut, MyJobOut

pytestmark = pytest.mark.api


def test_recruiter_edits_own_job(recruiter, job, api):
    word = unique_word()
    resp = recruiter.client.update_job(job["id"], **job_payload(title=f"Lead SDET {word}", max_exp=6))
    assert resp.status_code == 200
    JobOut.model_validate(resp.json())
    assert resp.json()["title"] == f"Lead SDET {word}"
    assert [j["id"] for j in api.search_jobs(q=word).json()["items"]] == [job["id"]]


@pytest.mark.security
def test_recruiter_cannot_edit_another_recruiters_job(make_user, job):
    intruder = make_user("recruiter")
    assert intruder.client.update_job(job["id"], **job_payload(title="Hijacked")).status_code == 403


@pytest.mark.security
def test_seeker_cannot_edit_job(seeker, job):
    assert seeker.client.update_job(job["id"], **job_payload()).status_code == 403


def test_edit_validates_like_create(recruiter, job):
    assert recruiter.client.update_job(job["id"], **job_payload(min_exp=5, max_exp=1)).status_code == 422


def test_my_jobs_lists_only_own_jobs_with_counts(recruiter, make_user, make_job, seeker):
    other = make_user("recruiter")
    mine = make_job()
    closed = make_job()
    make_job(owner=other)
    recruiter.client.close_job(closed["id"])
    app_id = seeker.client.apply(mine["id"]).json()["id"]
    recruiter.client.set_status(app_id, "shortlisted")

    jobs = recruiter.client.my_jobs().json()
    for j in jobs:
        MyJobOut.model_validate(j)
    by_id = {j["id"]: j for j in jobs}
    assert set(by_id) == {mine["id"], closed["id"]}
    assert (by_id[mine["id"]]["applicants"], by_id[mine["id"]]["shortlisted"]) == (1, 1)
    assert by_id[closed["id"]]["is_active"] is False


def test_seeker_applications_include_location_and_open_state(seeker, job):
    seeker.client.apply(job["id"])
    [item] = seeker.client.get("/api/me/applications").json()
    assert (item["location"], item["is_active"]) == (job["location"], True)


def test_admin_sees_platform_stats(admin, seeker, job):
    resp = admin.client.get("/api/admin/stats")
    assert resp.status_code == 200
    stats = AdminStatsOut.model_validate(resp.json())
    assert stats.users["admin"] >= 1 and stats.users["seeker"] >= 1 and stats.jobs["open"] >= 1


@pytest.mark.security
@pytest.mark.parametrize("role", ["seeker", "recruiter"])
def test_non_admin_cannot_read_stats(make_user, role):
    assert make_user(role).client.get("/api/admin/stats").status_code == 403


@pytest.mark.security
def test_admin_role_cannot_be_self_registered(api):
    assert api.register(**user_payload("admin")).status_code == 422
