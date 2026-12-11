"""Page Object 基类。

约定
----
1. 所有元素定位统一走 data-testid（前端加属性，测试不改选择器），
   CSS/XPath 只作为兜底，避免前端改样式就崩一片用例；
2. 页面对象只暴露"用户动作"和"可读状态"，不暴露裸 Locator 给用例；
3. 等待一律用 Playwright 的自动等待 / wait_for_function，禁止 time.sleep。
"""

from __future__ import annotations

from playwright.sync_api import Locator, Page, expect


class BasePage:
    path: str = "/"

    def __init__(self, page: Page, base_url: str) -> None:
        self.page = page
        self.base_url = base_url.rstrip("/")

    # ---------- 生命周期 ----------

    def open(self, query: str = "") -> "BasePage":
        self.page.goto(f"{self.base_url}{self.path}{query}", wait_until="domcontentloaded")
        return self

    # ---------- 元素操作 ----------

    def by_test_id(self, test_id: str) -> Locator:
        return self.page.get_by_test_id(test_id)

    def click(self, test_id: str) -> None:
        self.by_test_id(test_id).click()

    def fill(self, test_id: str, value: str) -> None:
        self.by_test_id(test_id).fill(value)

    def text(self, test_id: str) -> str:
        return self.by_test_id(test_id).inner_text().strip()

    def is_visible(self, test_id: str) -> bool:
        return self.by_test_id(test_id).is_visible()

    def wait_visible(self, test_id: str, timeout: int = 5000) -> None:
        expect(self.by_test_id(test_id)).to_be_visible(timeout=timeout)

    # ---------- 状态 ----------

    @property
    def url(self) -> str:
        return self.page.url

    def title(self) -> str:
        return self.page.title()
