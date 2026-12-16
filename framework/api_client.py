"""Thin, typed API client used by every API, DB and UI test.

Every request/response is recorded so a failing test's report shows exactly what was sent
and received — the first thing a developer asks for when reproducing a bug.
"""
from __future__ import annotations

import json
import logging

import requests

from framework.config import settings

log = logging.getLogger("hireloop.api")


class ApiClient:
    def __init__(self, base_url: str, token: str | None = None):
        self.base_url = base_url.rstrip("/")
        self.session = requests.Session()
        self.history: list[str] = []
        if token:
            self.authenticate(token)

    def authenticate(self, token: str) -> "ApiClient":
        self.session.headers["Authorization"] = f"Bearer {token}"
        return self

    def request(self, method: str, path: str, **kwargs) -> requests.Response:
        kwargs.setdefault("timeout", settings.request_timeout)
        resp = self.session.request(method, f"{self.base_url}{path}", **kwargs)
        entry = (f"{method} {path} body={json.dumps(kwargs.get('json'))} params={kwargs.get('params')}"
                 f" -> {resp.status_code} {resp.text[:500]}")
        self.history.append(entry)
        log.info(entry)
        return resp

    def get(self, path, **kw): return self.request("GET", path, **kw)
    def post(self, path, **kw): return self.request("POST", path, **kw)
    def patch(self, path, **kw): return self.request("PATCH", path, **kw)
    def put(self, path, **kw): return self.request("PUT", path, **kw)

    # ----- domain helpers (keep tests readable) -----

    def register(self, **user) -> requests.Response:
        return self.post("/api/auth/register", json=user)

    def login(self, email: str, password: str) -> requests.Response:
        return self.post("/api/auth/login", json={"email": email, "password": password})

    def search_jobs(self, **params) -> requests.Response:
        return self.get("/api/jobs", params=params)

    def create_job(self, **job) -> requests.Response:
        return self.post("/api/jobs", json=job)

    def apply(self, job_id: int) -> requests.Response:
        return self.post(f"/api/jobs/{job_id}/apply")

    def close_job(self, job_id: int) -> requests.Response:
        return self.patch(f"/api/jobs/{job_id}/close")

    def update_job(self, job_id: int, **job) -> requests.Response:
        return self.put(f"/api/jobs/{job_id}", json=job)

    def my_jobs(self) -> requests.Response:
        return self.get("/api/me/jobs")

    def set_status(self, application_id: int, status: str) -> requests.Response:
        return self.patch(f"/api/applications/{application_id}", json={"status": status})
