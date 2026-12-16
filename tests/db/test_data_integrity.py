"""Backend verification: check what the API actually stored in the database."""
import pytest

from framework.factories import user_payload

pytestmark = pytest.mark.db


def test_password_is_stored_hashed(api, db):
    payload = user_payload()
    api.register(**payload)
    row = db.user_by_email(payload["email"])
    assert row["password_hash"] != payload["password"]
    assert payload["password"] not in row["password_hash"]


def test_email_stored_lowercase(api, db):
    payload = user_payload()
    api.register(**payload | {"email": payload["email"].upper()})
    assert db.user_by_email(payload["email"])["email"] == payload["email"].lower()


def test_one_row_per_application(seeker, job, db):
    seeker.client.apply(job["id"])
    seeker.client.apply(job["id"])  # retry must not create a second row
    assert len(db.applications_for(job["id"], seeker.id)) == 1


def test_closing_job_is_a_soft_delete(recruiter, job, db):
    recruiter.client.close_job(job["id"])
    row = db.one("SELECT is_active FROM jobs WHERE id = ?", (job["id"],))
    assert row == {"is_active": 0}


def test_skills_stored_trimmed(make_job, db):
    job = make_job(skills=["  python ", "", "sql"])
    assert db.one("SELECT skills FROM jobs WHERE id = ?", (job["id"],))["skills"] == "python,sql"


def test_no_orphan_applications(db):
    orphans = db.query("""SELECT a.id FROM applications a
                          LEFT JOIN jobs j ON j.id = a.job_id
                          LEFT JOIN users u ON u.id = a.user_id
                          WHERE j.id IS NULL OR u.id IS NULL""")
    assert orphans == []
