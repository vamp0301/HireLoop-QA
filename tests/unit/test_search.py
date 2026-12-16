"""Unit tests for search ranking, filtering and pagination (no server)."""
import pytest

from app import search

pytestmark = pytest.mark.unit


def job(id, title="Engineer", skills="", description="", location="Noida",
        min_exp=0, max_exp=3, is_active=1):
    return dict(id=id, title=title, skills=skills, description=description, location=location,
                min_exp=min_exp, max_exp=max_exp, is_active=is_active)


class TestRelevance:
    def test_title_match_outweighs_skill_match(self):
        in_title = job(1, title="Python Developer")
        in_skills = job(2, skills="python,sql")
        assert search.relevance(in_title, "python") > search.relevance(in_skills, "python")

    def test_score_is_sum_of_weighted_hits(self):
        j = job(1, title="Python SDET", skills="python", description="python automation")
        assert search.relevance(j, "python") == (
            search.TITLE_WEIGHT + search.SKILL_WEIGHT + search.DESCRIPTION_WEIGHT)

    def test_matching_is_case_insensitive(self):
        assert search.relevance(job(1, title="PYTHON Dev"), "python") > 0

    def test_empty_query_scores_zero(self):
        assert search.relevance(job(1, title="Python"), "   ") == 0

    def test_special_tech_tokens_are_kept(self):
        assert search.relevance(job(1, skills="c++,c#,node.js"), "c++") > 0


class TestExperienceFilter:
    # Boundary value analysis on a 2–5 year band.
    @pytest.mark.parametrize("years,expected", [
        (1, False), (2, True), (3, True), (5, True), (6, False), (None, True),
    ])
    def test_boundaries(self, years, expected):
        assert search.matches_experience(job(1, min_exp=2, max_exp=5), years) is expected


class TestSearch:
    def test_inactive_jobs_are_excluded(self):
        result = search.search([job(1, is_active=0), job(2)])
        assert [j["id"] for j in result.items] == [2]

    def test_non_matching_jobs_excluded_when_query_given(self):
        result = search.search([job(1, title="Java Dev"), job(2, title="Python Dev")], "python")
        assert [j["id"] for j in result.items] == [2]

    def test_ties_broken_by_newest_first(self):
        result = search.search([job(1, title="QA"), job(2, title="QA"), job(3, title="QA")], "qa")
        assert [j["id"] for j in result.items] == [3, 2, 1]

    def test_location_filter_ignores_case_and_whitespace(self):
        result = search.search([job(1, location="Noida"), job(2, location="Pune")], location=" noida ")
        assert [j["id"] for j in result.items] == [1]

    @pytest.mark.parametrize("total,size,pages", [(0, 10, 0), (1, 10, 1), (10, 10, 1), (11, 10, 2)])
    def test_total_pages(self, total, size, pages):
        jobs = [job(i) for i in range(1, total + 1)]
        assert search.search(jobs, size=size).total_pages == pages

    def test_pages_cover_every_result_exactly_once(self):
        jobs = [job(i) for i in range(1, 24)]
        seen = []
        for page in range(1, 4):
            seen += [j["id"] for j in search.search(jobs, page=page, size=10).items]
        assert sorted(seen) == list(range(1, 24))

    def test_page_past_end_is_empty(self):
        assert search.search([job(1)], page=5).items == []
