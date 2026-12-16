"""Job search: filtering, relevance ranking and pagination.

Kept as pure functions so it can be unit-tested without the web layer.
"""
import math
import re
from dataclasses import dataclass

from app import faults

TITLE_WEIGHT = 3
SKILL_WEIGHT = 2
DESCRIPTION_WEIGHT = 1


def tokenize(text: str) -> list[str]:
    if not faults.enabled("case_sensitive_search"):
        text = text.lower()
    return re.findall(r"[a-zA-Z0-9+#.]+", text)


def relevance(job: dict, query: str) -> int:
    """Weighted keyword score: title hits count most, then skills, then description."""
    terms = set(tokenize(query))
    if not terms:
        return 0
    title = set(tokenize(job["title"]))
    skills = set(tokenize(job["skills"].replace(",", " ")))
    desc = set(tokenize(job["description"]))
    return sum(
        TITLE_WEIGHT * (t in title) + SKILL_WEIGHT * (t in skills) + DESCRIPTION_WEIGHT * (t in desc)
        for t in terms
    )


def matches_experience(job: dict, years: int | None) -> bool:
    return years is None or job["min_exp"] <= years <= job["max_exp"]


def matches_location(job: dict, location: str | None) -> bool:
    return not location or job["location"].lower() == location.strip().lower()


@dataclass
class Page:
    items: list[dict]
    page: int
    size: int
    total: int

    @property
    def total_pages(self) -> int:
        return math.ceil(self.total / self.size) if self.total else 0


def search(jobs: list[dict], query: str = "", location: str | None = None,
           experience: int | None = None, page: int = 1, size: int = 10) -> Page:
    """Filter, rank (score desc, then newest id first) and paginate."""
    results = []
    for job in jobs:
        if not job["is_active"]:
            continue
        if not (matches_location(job, location) and matches_experience(job, experience)):
            continue
        score = relevance(job, query)
        if query.strip() and score == 0:
            continue
        results.append({**job, "score": score})

    results.sort(key=lambda j: (-j["score"], -j["id"]))
    start = (page - 1) * size
    if faults.enabled("pagination_off_by_one"):
        start += 1
    return Page(items=results[start:start + size], page=page, size=size, total=len(results))
