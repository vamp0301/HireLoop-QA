import pytest
from playwright.sync_api import expect

from framework.factories import unique_email, unique_word, user_payload

pytestmark = pytest.mark.ui


def test_new_seeker_registers_and_is_signed_in(register_page, login_page, db):
    email = unique_email("ui")
    register_page.register("Meera Iyer", email, "Str0ngPass!")
    expect(login_page.welcome).to_have_text("Hi, Meera Iyer")
    expect(login_page.form).to_be_hidden()
    assert db.user_by_email(email)["role"] == "seeker"


def test_registration_shows_server_validation(register_page):
    register_page.register("Short Pw", unique_email("ui"), "short")
    expect(register_page.error).to_contain_text("at least 8 characters")


def test_registering_a_taken_email_shows_error(register_page, seeker):
    register_page.register("Someone", seeker.email, "Str0ngPass!")
    expect(register_page.error).to_have_text("email already registered")


@pytest.mark.smoke
def test_recruiter_posts_job_then_shortlists_applicant(logged_in_recruiter, recruiter_page, make_user, db):
    word = unique_word()
    title = f"Automation Lead {word}"
    recruiter_page.post_job(title=title, company="Acme QA", location="Pune", min_exp=3, max_exp=6,
                            salary=20, skills=f"python, {word}")
    expect(recruiter_page.toast).to_have_text(f"Posted {title}")

    job = db.one("SELECT * FROM jobs WHERE title = ?", (title,))
    assert (job["recruiter_id"], job["skills"]) == (logged_in_recruiter.id, f"python,{word}")
    row = recruiter_page.row_for(job["id"])
    expect(row.get_by_test_id("job-status")).to_have_text("open")

    applicant = make_user("seeker")
    applicant.client.apply(job["id"])
    recruiter_page.page.reload()
    rows = recruiter_page.open_applicants(job["id"])
    expect(rows).to_have_count(1)
    rows.first.get_by_test_id("shortlist-button").click()
    expect(rows.first.get_by_test_id("applicant-status")).to_have_text("shortlisted")
    assert db.applications_for(job["id"], applicant.id)[0]["status"] == "shortlisted"


def test_job_form_rejects_inverted_experience_range(logged_in_recruiter, recruiter_page):
    recruiter_page.post_job(title="Bad Range Job", company="Acme", location="Pune", min_exp=6, max_exp=2)
    expect(recruiter_page.by_test_id("job-form-error")).to_contain_text("Maximum experience can’t be less than minimum experience")


def test_recruiter_closes_job_and_it_leaves_search(logged_in_recruiter, recruiter_page, make_job, api, page):
    word = unique_word()
    job = make_job(skills=[word])
    recruiter_page.open_postings()
    page.once("dialog", lambda d: d.accept())
    recruiter_page.row_for(job["id"]).get_by_test_id("close-job").click()
    expect(recruiter_page.row_for(job["id"]).get_by_test_id("job-status")).to_have_text("closed")
    assert api.search_jobs(q=word).json()["total"] == 0


def test_seeker_cannot_open_recruiter_pages(logged_in_seeker, page):
    page.goto("/#/recruiter")
    expect(page.get_by_test_id("missing-heading")).to_be_visible()
    expect(page.get_by_test_id("recruiter-section")).to_be_hidden()


def test_job_detail_page_shows_full_posting(login_page, jobs_page, make_job, page):
    word = unique_word()
    job = make_job(title=f"Detail {word}", description="Line one.\nLine two.")
    jobs_page.search(word)
    jobs_page.titles.first.click()
    expect(page.get_by_test_id("detail-title")).to_have_text(job["title"])
    expect(page.get_by_test_id("detail-salary")).to_have_text("₹8.5 LPA")


def test_job_form_lists_missing_required_fields(logged_in_recruiter, recruiter_page):
    recruiter_page.post_job()
    expect(recruiter_page.by_test_id("job-form-error")).to_have_text(
        "Fill in job title, company, location, minimum experience (years), maximum experience (years).")


def test_admin_overview_shows_live_counts(admin, login_page, page):
    login_page.login(admin.email, admin.password)
    expect(page.get_by_test_id("admin-section")).to_be_visible()
    expect(page.get_by_test_id("admin-counts").locator("tr")).to_have_count(8)
