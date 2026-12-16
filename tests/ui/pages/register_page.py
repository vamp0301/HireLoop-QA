from tests.ui.pages.base_page import BasePage


class RegisterPage(BasePage):
    def register(self, name: str, email: str, password: str, role: str = "seeker") -> None:
        self.by_test_id("tab-register").click()
        self.by_test_id(f"register-role-{role}").check()
        self.by_test_id("register-name").fill(name)
        self.by_test_id("register-email").fill(email)
        self.by_test_id("register-password").fill(password)
        self.by_test_id("register-submit").click()

    @property
    def error(self):
        return self.by_test_id("register-error")
