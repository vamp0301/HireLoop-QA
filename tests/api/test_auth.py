"""Registration and login."""
import json
from pathlib import Path

import pytest

from framework.factories import user_payload

pytestmark = pytest.mark.api

INVALID = json.loads((Path(__file__).parents[1] / "data" / "invalid_registrations.json").read_text())


@pytest.mark.smoke
def test_register_then_login(api):
    payload = user_payload("seeker")
    created = api.register(**payload)
    assert created.status_code == 201
    assert created.json()["email"] == payload["email"]
    assert "password" not in created.json()

    login = api.login(payload["email"], payload["password"])
    assert login.status_code == 200
    assert login.json()["role"] == "seeker"


def test_email_is_case_insensitive(api):
    payload = user_payload("seeker")
    api.register(**payload | {"email": payload["email"].upper()})
    assert api.login(payload["email"], payload["password"]).status_code == 200


def test_duplicate_email_rejected(api):
    payload = user_payload("seeker")
    assert api.register(**payload).status_code == 201
    assert api.register(**payload).status_code == 409


def test_password_of_exactly_8_chars_accepted(api):
    # Boundary: 7 is rejected (see data-driven cases), 8 is the minimum valid length.
    assert api.register(**user_payload(password="Abcd123!")).status_code == 201


@pytest.mark.parametrize("case", INVALID, ids=[c["id"] for c in INVALID])
def test_invalid_registration_rejected(api, case):
    payload = user_payload()
    if "override" in case:
        override = dict(case["override"])
        if override.get("name") == "x81":
            override["name"] = "x" * 81
        payload |= override
    if "remove" in case:
        payload.pop(case["remove"])
    resp = api.register(**payload)
    assert resp.status_code == 422, resp.text


@pytest.mark.security
def test_wrong_password_and_unknown_email_give_same_error(api, seeker):
    wrong_pw = api.login(seeker.email, "WrongPass123")
    unknown = api.login("nobody-here@example.com", "WrongPass123")
    assert wrong_pw.status_code == unknown.status_code == 401
    # Identical messages prevent attackers from discovering which emails are registered.
    assert wrong_pw.json() == unknown.json()


@pytest.mark.security
@pytest.mark.parametrize("header", [None, "Bearer", "Bearer garbage", "Token abc", "Bearer a.b"])
def test_protected_endpoint_requires_valid_token(api, header):
    headers = {"Authorization": header} if header else {}
    assert api.get("/api/me", headers=headers).status_code == 401


def test_me_returns_current_user(seeker):
    resp = seeker.client.get("/api/me")
    assert resp.status_code == 200
    assert resp.json() == {"id": seeker.id, "email": seeker.email, "name": seeker.name, "role": "seeker"}
