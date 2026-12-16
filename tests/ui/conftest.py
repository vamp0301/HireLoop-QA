import pytest

from tests.ui.pages.jobs_page import JobsPage
from tests.ui.pages.login_page import LoginPage
from tests.ui.pages.recruiter_page import RecruiterPage
from tests.ui.pages.register_page import RegisterPage


@pytest.fixture
def login_page(page) -> LoginPage:
    return LoginPage(page).open()


@pytest.fixture
def jobs_page(page) -> JobsPage:
    return JobsPage(page)


@pytest.fixture
def logged_in_seeker(login_page, seeker):
    login_page.login(seeker.email, seeker.password)
    login_page.welcome.wait_for()
    return seeker


@pytest.fixture
def register_page(login_page, page) -> RegisterPage:
    return RegisterPage(page)


@pytest.fixture
def recruiter_page(page) -> RecruiterPage:
    return RecruiterPage(page)


@pytest.fixture
def logged_in_recruiter(login_page, recruiter):
    login_page.login(recruiter.email, recruiter.password)
    login_page.welcome.wait_for()
    return recruiter
