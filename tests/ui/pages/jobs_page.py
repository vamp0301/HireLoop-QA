from playwright.sync_api import Locator

from tests.ui.pages.base_page import BasePage


class JobsPage(BasePage):
    def search(self, keyword: str = "", location: str = "", experience: int | None = None) -> None:
        self.by_test_id("search-keyword").fill(keyword)
        self.by_test_id("search-location").fill(location)
        self.by_test_id("search-experience").fill("" if experience is None else str(experience))
        self.by_test_id("search-submit").click()

    @property
    def cards(self) -> Locator:
        return self.by_test_id("job-card")

    @property
    def titles(self) -> Locator:
        return self.cards.get_by_test_id("job-title")

    @property
    def result_count(self) -> Locator:
        return self.by_test_id("result-count")

    @property
    def page_info(self) -> Locator:
        return self.by_test_id("page-info")

    def card_for(self, job_id: int) -> Locator:
        return self.page.locator(f'[data-testid="job-card"][data-job-id="{job_id}"]')

    def apply_to(self, job_id: int) -> Locator:
        button = self.card_for(job_id).get_by_test_id("apply-button")
        button.click()
        return button

    def next_page(self) -> None:
        self.by_test_id("next-page").click()

    def open_my_applications(self) -> Locator:
        self.by_test_id("nav-applications").click()
        return self.by_test_id("application-item")
