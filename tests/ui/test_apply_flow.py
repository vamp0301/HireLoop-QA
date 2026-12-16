import pytest
from playwright.sync_api import expect

from framework.factories import unique_word

pytestmark = pytest.mark.ui


@pytest.mark.smoke
def test_seeker_applies_and_sees_application(logged_in_seeker, jobs_page, make_job, db):
    word = unique_word()
    job = make_job(title=f"QA Engineer {word}")
    jobs_page.search(word)

    button = jobs_page.apply_to(job["id"])
    expect(button).to_have_text("Applied")
    expect(button).to_be_disabled()
    expect(jobs_page.toast).to_contain_text(f"Applied to {job['title']}")

    items = jobs_page.open_my_applications()
    expect(items).to_have_count(1)
    expect(items.first).to_contain_text(f"{job['title']} at {job['company']} — applied")

    # UI action -> verified in the database.
    assert len(db.applications_for(job["id"], logged_in_seeker.id)) == 1


def test_apply_button_hidden_when_logged_out(login_page, jobs_page, make_job):
    word = unique_word()
    job = make_job(skills=[word])
    jobs_page.search(word)
    expect(jobs_page.card_for(job["id"]).get_by_test_id("apply-button")).to_have_count(0)


def test_applying_twice_shows_error(logged_in_seeker, jobs_page, make_job, page):
    word = unique_word()
    job = make_job(skills=[word])
    logged_in_seeker.client.apply(job["id"])  # already applied via API (e.g. another tab)
    jobs_page.search(word)
    jobs_page.apply_to(job["id"])
    expect(jobs_page.toast).to_have_text("already applied")
