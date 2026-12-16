from tests.ui.pages.base_page import BasePage


class LoginPage(BasePage):
    def open(self) -> "LoginPage":
        self.page.goto("/")
        return self

    def login(self, email: str, password: str) -> None:
        self.by_test_id("login-email").fill(email)
        self.by_test_id("login-password").fill(password)
        self.by_test_id("login-submit").click()

    @property
    def error(self):
        return self.by_test_id("login-error")

    @property
    def form(self):
        return self.by_test_id("login-section")

    @property
    def welcome(self):
        return self.by_test_id("welcome")

    def logout(self) -> None:
        self.by_test_id("logout").click()
