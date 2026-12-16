import pytest
from playwright.sync_api import expect

from framework.factories import unique_word

pytestmark = pytest.mark.ui


@pytest.mark.smoke
def test_keyword_search_shows_matching_jobs(login_page, jobs_page, make_job):
    word = unique_word()
    job = make_job(title=f"SDET {word}", company="Info Systems")
    jobs_page.search(word)
    expect(jobs_page.cards).to_have_count(1)
    expect(jobs_page.titles.first).to_have_text(job["title"])
    expect(jobs_page.result_count).to_have_text("1 jobs found")


def test_no_results_message(login_page, jobs_page):
    jobs_page.search(unique_word())
    expect(jobs_page.cards).to_have_count(0)
    expect(jobs_page.result_count).to_have_text("No jobs found")


def test_location_and_experience_filters(login_page, jobs_page, make_job):
    word = unique_word()
    match = make_job(skills=[word], location="Pune", min_exp=1, max_exp=3)
    make_job(skills=[word], location="Delhi", min_exp=1, max_exp=3)
    jobs_page.search(word, location="Pune", experience=2)
    expect(jobs_page.cards).to_have_count(1)
    expect(jobs_page.card_for(match["id"])).to_be_visible()


def test_pagination(login_page, jobs_page, make_job):
    word = unique_word()
    for _ in range(7):  # UI page size is 5
        make_job(skills=[word])
    jobs_page.search(word)
    expect(jobs_page.page_info).to_have_text("Page 1 of 2")
    expect(jobs_page.cards).to_have_count(5)
    jobs_page.next_page()
    expect(jobs_page.page_info).to_have_text("Page 2 of 2")
    expect(jobs_page.cards).to_have_count(2)


def test_job_text_is_not_rendered_as_html(login_page, jobs_page, make_job, page):
    """XSS check: a malicious job title must show as text, never execute."""
    word = unique_word()
    payload = f'<img src=x onerror="window.__xss=1"> {word}'
    make_job(title=payload)
    jobs_page.search(word)
    expect(jobs_page.titles.first).to_have_text(payload)
    assert page.evaluate("window.__xss") is None
