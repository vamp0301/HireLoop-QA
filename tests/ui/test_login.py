import pytest
from playwright.sync_api import expect

pytestmark = pytest.mark.ui


@pytest.mark.smoke
def test_seeker_can_log_in_and_out(login_page, seeker):
    login_page.login(seeker.email, seeker.password)
    expect(login_page.welcome).to_have_text(f"Hi, {seeker.name}")
    expect(login_page.form).to_be_hidden()

    login_page.logout()
    expect(login_page.form).to_be_visible()


def test_wrong_password_shows_error(login_page, seeker):
    login_page.login(seeker.email, "WrongPass123")
    expect(login_page.error).to_have_text("invalid email or password")
    expect(login_page.welcome).to_be_hidden()


def test_session_survives_reload(login_page, seeker, page):
    login_page.login(seeker.email, seeker.password)
    expect(login_page.welcome).to_be_visible()
    page.reload()
    expect(login_page.welcome).to_have_text(f"Hi, {seeker.name}")
