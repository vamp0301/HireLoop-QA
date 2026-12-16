"""Central test configuration, overridable by environment variables (local, CI, staging)."""
import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    # If BASE_URL is set, tests run against that deployed environment instead of a local server.
    base_url: str | None = os.environ.get("BASE_URL")
    headless: bool = os.environ.get("HEADED", "0") != "1"
    request_timeout: float = float(os.environ.get("REQUEST_TIMEOUT", "10"))
    default_password: str = "Str0ngPass!"


settings = Settings()
