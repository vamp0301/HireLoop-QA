"""Password hashing and signed bearer tokens (stdlib only)."""
import base64
import hashlib
import hmac
import os
import time

SECRET = os.environ.get("HIRELOOP_SECRET", "dev-secret-change-me").encode()
TOKEN_TTL_SECONDS = 60 * 60


def hash_password(password: str, salt: bytes | None = None) -> str:
    salt = salt or os.urandom(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 100_000)
    return f"{salt.hex()}${digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    salt_hex, _ = stored.split("$", 1)
    return hmac.compare_digest(hash_password(password, bytes.fromhex(salt_hex)), stored)


def _sign(payload: bytes) -> str:
    return hmac.new(SECRET, payload, hashlib.sha256).hexdigest()


def issue_token(user_id: int, now: float | None = None) -> str:
    exp = int((now or time.time()) + TOKEN_TTL_SECONDS)
    payload = f"{user_id}:{exp}".encode()
    return base64.urlsafe_b64encode(payload).decode() + "." + _sign(payload)


def read_token(token: str, now: float | None = None) -> int | None:
    """Return the user id for a valid, unexpired token, else None."""
    try:
        encoded, signature = token.split(".", 1)
        payload = base64.urlsafe_b64decode(encoded.encode())
        if not hmac.compare_digest(_sign(payload), signature):
            return None
        user_id, exp = payload.decode().split(":")
        if int(exp) < (now or time.time()):
            return None
        return int(user_id)
    except (ValueError, UnicodeDecodeError):
        return None
