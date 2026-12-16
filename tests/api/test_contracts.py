"""Contract tests: response bodies must match the documented schemas exactly."""
import pytest

from framework.factories import user_payload
from framework.schemas import ApplicationOut, ErrorOut, JobOut, JobPage, TokenOut, UserOut

pytestmark = [pytest.mark.api, pytest.mark.contract]


def test_register_and_login_contracts(api):
    payload = user_payload("recruiter")
    UserOut.model_validate(api.register(**payload).json())
    TokenOut.model_validate(api.login(payload["email"], payload["password"]).json())


def test_job_contract(api, job):
    JobOut.model_validate(api.get(f"/api/jobs/{job['id']}").json())


def test_search_contract(api, job):
    JobPage.model_validate(api.search_jobs().json())


def test_application_contract(seeker, job):
    ApplicationOut.model_validate(seeker.client.apply(job["id"]).json())


@pytest.mark.parametrize("path", ["/api/jobs/999999", "/api/me"])
def test_error_contract(api, path):
    ErrorOut.model_validate(api.get(path).json())
