"""The AI generator's output formatting (no API call)."""
import ast

import pytest

from ai.testgen import TestCase, TestSuite, to_markdown, to_pytest

pytestmark = pytest.mark.unit


def case(**overrides) -> TestCase:
    return TestCase(**{
        "id": "TC-APPLY-001", "title": "Seeker applies to open job", "type": "positive",
        "priority": "P0", "preconditions": ["an open job exists"],
        "steps": ["Log in as seeker", "POST /api/jobs/{id}/apply"], "expected": "201 with status applied",
        "automatable_via": "api",
    } | overrides)


def test_markdown_lists_every_case():
    md = to_markdown(TestSuite(feature="Apply", cases=[case(), case(id="TC-APPLY-002")]))
    assert "| TC-APPLY-001 |" in md and "| TC-APPLY-002 |" in md
    assert "1. Log in as seeker" in md


def test_pytest_skeleton_is_valid_python_and_skips_manual_cases():
    suite = TestSuite(feature="Apply", cases=[
        case(),
        case(id="TC-APPLY-009", title="Ask PM about re-apply after rejection", type="clarification"),
        case(id="TC-APPLY-010", title="Visual check", automatable_via="manual"),
    ])
    tree = ast.parse(to_pytest(suite))
    funcs = [n.name for n in tree.body if isinstance(n, ast.FunctionDef)]
    assert funcs == ["test_seeker_applies_to_open_job"]
