import pytest

from tests.ui.pages.jobs_page import JobsPage
from tests.ui.pages.login_page import LoginPage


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
