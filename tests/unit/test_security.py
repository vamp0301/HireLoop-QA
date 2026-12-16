"""Unit tests for password hashing and token signing."""
import pytest

from app import security

pytestmark = pytest.mark.unit


def test_password_round_trip():
    stored = security.hash_password("Secret123!")
    assert security.verify_password("Secret123!", stored)
    assert not security.verify_password("secret123!", stored)


def test_same_password_gets_different_salts():
    assert security.hash_password("Secret123!") != security.hash_password("Secret123!")


def test_token_round_trip():
    assert security.read_token(security.issue_token(42)) == 42


def test_expired_token_rejected():
    token = security.issue_token(42, now=1_000)
    assert security.read_token(token, now=1_000 + security.TOKEN_TTL_SECONDS + 1) is None


def test_tampered_token_rejected():
    token = security.issue_token(42)
    payload, sig = token.split(".")
    forged = security.issue_token(1).split(".")[0] + "." + sig  # swap user id, keep signature
    assert security.read_token(forged) is None


@pytest.mark.parametrize("garbage", ["", "abc", "a.b", "....", "bm90LWEtdG9rZW4=.deadbeef"])
def test_malformed_tokens_rejected(garbage):
    assert security.read_token(garbage) is None
