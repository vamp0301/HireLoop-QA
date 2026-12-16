"""Shared fixtures: server lifecycle, authenticated clients, and test data.

By default a fresh HireLoop server is started on a free port with its own temporary database
(one per xdist worker), so the suite is hermetic. Set BASE_URL to run against a deployed env.
"""
import os
import socket
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path

import pytest
import requests

from framework.api_client import ApiClient
from framework.config import settings
from framework.db_helper import DbHelper
from framework.factories import job_payload, user_payload

ROOT = Path(__file__).resolve().parents[1]


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@dataclass
class Server:
    url: str
    db_path: str | None  # None when testing a remote environment


@pytest.fixture(scope="session")
def server(tmp_path_factory) -> Server:
    if settings.base_url:
        yield Server(settings.base_url, None)
        return

    port = _free_port()
    db_path = str(tmp_path_factory.mktemp("db") / "hireloop.db")
    env = os.environ | {"HIRELOOP_DB": db_path, "HIRELOOP_ENV": "test"}
    log_file = open(tmp_path_factory.mktemp("logs") / "server.log", "w")
    proc = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "app.main:app", "--port", str(port), "--log-level", "warning"],
        cwd=ROOT, env=env, stdout=log_file, stderr=subprocess.STDOUT,
    )
    url = f"http://127.0.0.1:{port}"
    deadline = time.time() + 20
    while time.time() < deadline:
        try:
            if requests.get(f"{url}/health", timeout=1).ok:
                break
        except requests.ConnectionError:
            time.sleep(0.2)
    else:
        proc.kill()
        raise RuntimeError(f"HireLoop did not start; see {log_file.name}")

    yield Server(url, db_path)
    proc.terminate()
    proc.wait(timeout=10)
    log_file.close()


@pytest.fixture(scope="session")
def base_url(server) -> str:
    """Overrides pytest-base-url so Playwright's page.goto('/') hits our server."""
    return server.url


@pytest.fixture
def db(server) -> DbHelper:
    if not server.db_path:
        pytest.skip("DB checks need a local server (BASE_URL is set)")
    return DbHelper(server.db_path)


# ---------- clients & data ----------

_clients: list[ApiClient] = []


@pytest.fixture
def api(server) -> ApiClient:
    """Anonymous client."""
    client = ApiClient(server.url)
    _clients.append(client)
    return client


@dataclass
class Actor:
    client: ApiClient
    id: int
    email: str
    password: str
    name: str
    role: str


@pytest.fixture
def make_user(server):
    def _make(role: str = "seeker") -> Actor:
        client = ApiClient(server.url)
        _clients.append(client)
        payload = user_payload(role)
        created = client.register(**payload)
        assert created.status_code == 201, created.text
        token = client.login(payload["email"], payload["password"]).json()["token"]
        client.authenticate(token)
        return Actor(client, created.json()["id"], payload["email"], payload["password"],
                     payload["name"], role)
    return _make


@pytest.fixture
def seeker(make_user) -> Actor:
    return make_user("seeker")


@pytest.fixture
def recruiter(make_user) -> Actor:
    return make_user("recruiter")


@pytest.fixture
def admin(server) -> Actor:
    """Admins can't self-register; create one the way an operator would, with the CLI."""
    if not server.db_path:
        pytest.skip("creating an admin needs a local server (BASE_URL is set)")
    payload = user_payload("admin")
    subprocess.run(
        [sys.executable, "-m", "app.cli", "create-admin", payload["email"], payload["name"],
         "--password", payload["password"]],
        cwd=ROOT, env=os.environ | {"HIRELOOP_DB": server.db_path}, check=True, capture_output=True,
    )
    client = ApiClient(server.url)
    _clients.append(client)
    login = client.login(payload["email"], payload["password"]).json()
    client.authenticate(login["token"])
    me = client.get("/api/me").json()
    return Actor(client, me["id"], payload["email"], payload["password"], payload["name"], "admin")


@pytest.fixture
def make_job(recruiter):
    def _make(owner: Actor | None = None, **overrides) -> dict:
        resp = (owner or recruiter).client.create_job(**job_payload(**overrides))
        assert resp.status_code == 201, resp.text
        return resp.json()
    return _make


@pytest.fixture
def job(make_job) -> dict:
    return make_job()


# ---------- reporting ----------

@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    """On failure, attach every API call the test made — instant repro steps for the bug report."""
    outcome = yield
    report = outcome.get_result()
    if report.when == "call" and report.failed and _clients:
        calls = "\n".join(line for c in _clients for line in c.history)
        report.sections.append(("API calls", calls or "(none)"))
    if report.when == "teardown":
        _clients.clear()
