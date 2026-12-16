from playwright.sync_api import Locator

from tests.ui.pages.base_page import BasePage


class RecruiterPage(BasePage):
    def open_postings(self) -> Locator:
        self.by_test_id("nav-my-jobs").click()
        return self.by_test_id("my-job-row")

    def row_for(self, job_id: int) -> Locator:
        return self.page.locator(f'[data-testid="my-job-row"][data-job-id="{job_id}"]')

    def post_job(self, **fields) -> None:
        self.by_test_id("post-job-link").click()
        self.fill_job_form(**fields)

    def fill_job_form(self, **fields) -> None:
        for name, value in fields.items():
            self.by_test_id(f"job-form-{name.replace('_', '-')}").fill(str(value))
        self.by_test_id("job-form-submit").click()

    def open_applicants(self, job_id: int) -> Locator:
        self.row_for(job_id).get_by_test_id("view-applicants").click()
        return self.by_test_id("applicant-row")
