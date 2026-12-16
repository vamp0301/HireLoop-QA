"""Fault injection: deliberately re-introduce known bugs to prove the test suite catches them.

    HIRELOOP_FAULTS=all                     -> every fault on
    HIRELOOP_FAULTS=duplicate_apply,idor    -> chosen faults on

Each fault is a realistic regression an SDET would want a test guarding against.
"""
import os

KNOWN_FAULTS = {
    "duplicate_apply": "Same seeker can apply to the same job twice",
    "idor_close_job": "Any recruiter can close another recruiter's job (IDOR)",
    "pagination_off_by_one": "Search pagination skips the first result",
    "case_sensitive_search": "Keyword search ignores results with different casing",
    "weak_password": "Registration accepts passwords shorter than 8 characters",
}


def enabled(name: str) -> bool:
    raw = os.environ.get("HIRELOOP_FAULTS", "")
    active = set(KNOWN_FAULTS) if raw.strip() == "all" else {f.strip() for f in raw.split(",")}
    return name in active
