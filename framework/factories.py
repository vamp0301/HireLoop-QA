"""Test data builders. Every value is unique per call, so tests never depend on each other's
data and can run in parallel (pytest -n auto) without a shared reset."""
import uuid

from faker import Faker

from framework.config import settings

fake = Faker("en_IN")


def unique_email(prefix: str = "user") -> str:
    return f"{prefix}.{uuid.uuid4().hex[:10]}@example.com"


def user_payload(role: str = "seeker", **overrides) -> dict:
    return {
        "email": unique_email(role),
        "password": settings.default_password,
        "name": fake.name(),
        "role": role,
    } | overrides


def job_payload(**overrides) -> dict:
    return {
        "title": "Software Development Engineer in Test",
        "company": fake.company(),
        "location": "Noida",
        "min_exp": 0,
        "max_exp": 2,
        "salary_lpa": 8.5,
        "skills": ["python", "selenium", "api testing"],
        "description": "Build automation frameworks for high-traffic consumer products.",
    } | overrides


def unique_word() -> str:
    """A token no other test will use, so a keyword search returns only this test's jobs."""
    return "kw" + uuid.uuid4().hex[:8]
