"""Response contracts. Contract tests validate API payloads against these models,
so a renamed field or changed type fails loudly instead of breaking a client silently."""
from typing import Literal

from pydantic import BaseModel, ConfigDict


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class UserOut(Strict):
    id: int
    email: str
    name: str
    role: Literal["seeker", "recruiter", "admin"]


class TokenOut(Strict):
    token: str
    role: Literal["seeker", "recruiter", "admin"]
    name: str


class JobOut(Strict):
    id: int
    title: str
    company: str
    location: str
    min_exp: int
    max_exp: int
    salary_lpa: float | None
    skills: list[str]
    description: str
    recruiter_id: int
    is_active: bool
    created_at: str


class JobSearchItem(JobOut):
    score: int


class JobPage(Strict):
    items: list[JobSearchItem]
    page: int
    size: int
    total: int
    total_pages: int


class ApplicationOut(Strict):
    id: int
    job_id: int
    status: Literal["applied", "shortlisted", "rejected"]


class MyJobOut(JobOut):
    applicants: int
    shortlisted: int


class AdminStatsOut(Strict):
    users: dict[Literal["seeker", "recruiter", "admin"], int]
    jobs: dict[Literal["open", "closed"], int]
    applications: dict[Literal["applied", "shortlisted", "rejected"], int]
    test_run: dict | None
    fault_check: dict | None


class ErrorOut(BaseModel):
    detail: str | list
