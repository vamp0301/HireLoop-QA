"""Job posting and search."""
import pytest

from framework.factories import job_payload, unique_word

pytestmark = pytest.mark.api


@pytest.mark.smoke
def test_recruiter_posts_job_and_it_is_searchable(api, make_job):
    word = unique_word()
    created = make_job(title=f"SDET {word}")
    found = api.search_jobs(q=word).json()
    assert [j["id"] for j in found["items"]] == [created["id"]]


def test_get_job_by_id(api, job):
    resp = api.get(f"/api/jobs/{job['id']}")
    assert resp.status_code == 200
    assert resp.json() == job


def test_unknown_job_returns_404(api):
    assert api.get("/api/jobs/999999").status_code == 404


@pytest.mark.parametrize("override", [
    {"min_exp": 5, "max_exp": 2},
    {"min_exp": -1},
    {"max_exp": 51},
    {"salary_lpa": 0},
    {"title": "X"},
    {"company": ""},
], ids=["max-below-min", "negative-exp", "exp-over-50", "zero-salary", "title-too-short", "empty-company"])
def test_invalid_job_rejected(recruiter, override):
    assert recruiter.client.create_job(**job_payload(**override)).status_code == 422


def test_search_is_case_insensitive(api, make_job):
    word = unique_word()
    make_job(title=f"Automation {word.upper()}")
    assert api.search_jobs(q=word.lower()).json()["total"] == 1


def test_title_match_ranks_above_skill_match(api, make_job):
    word = unique_word()
    skill_hit = make_job(title="QA Engineer", skills=[word])
    title_hit = make_job(title=f"{word} Engineer", skills=["java"])
    ids = [j["id"] for j in api.search_jobs(q=word).json()["items"]]
    assert ids == [title_hit["id"], skill_hit["id"]]


def test_filters_combine(api, make_job):
    word = unique_word()
    match = make_job(skills=[word], location="Bengaluru", min_exp=2, max_exp=5)
    make_job(skills=[word], location="Noida", min_exp=2, max_exp=5)       # wrong city
    make_job(skills=[word], location="Bengaluru", min_exp=6, max_exp=9)   # too senior
    items = api.search_jobs(q=word, location="bengaluru", experience=3).json()["items"]
    assert [j["id"] for j in items] == [match["id"]]


def test_pagination_returns_every_job_once(api, make_job):
    word = unique_word()
    created = {make_job(skills=[word])["id"] for _ in range(7)}
    page1 = api.search_jobs(q=word, size=3, page=1).json()
    assert page1["total"] == 7 and page1["total_pages"] == 3
    seen = []
    for page in (1, 2, 3):
        seen += [j["id"] for j in api.search_jobs(q=word, size=3, page=page).json()["items"]]
    assert sorted(seen) == sorted(created)


@pytest.mark.parametrize("params", [{"page": 0}, {"size": 0}, {"size": 51}, {"experience": -1}])
def test_invalid_search_params_rejected(api, params):
    assert api.search_jobs(**params).status_code == 422


def test_closed_job_hidden_from_search(api, recruiter, make_job):
    word = unique_word()
    job = make_job(skills=[word])
    assert recruiter.client.close_job(job["id"]).status_code == 200
    assert api.search_jobs(q=word).json()["total"] == 0
