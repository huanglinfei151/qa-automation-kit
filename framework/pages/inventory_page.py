"""用户列表页对象。

页面每次重新渲染会自增 window.__renderSeq，页面对象靠它判断
"这一次操作引发的异步渲染是否已经完成"，比固定 sleep 稳定得多。
"""

from __future__ import annotations

from playwright.sync_api import Locator

from framework.pages.base_page import BasePage


class InventoryPage(BasePage):
    path = "/inventory.html"

    TABLE = "user-table"
    ROW = "user-row"
    CELL_NAME = "cell-name"
    SEARCH = "search-input"
    SORT_NAME = "sort-name"
    TOTAL = "total-count"
    PAGE_INFO = "page-info"
    NEXT = "next-page"
    PREV = "prev-page"

    def wait_loaded(self) -> "InventoryPage":
        self.wait_visible(self.TABLE)
        self.page.wait_for_function("() => (window.__renderSeq || 0) >= 1")
        return self

    # ---------- 读取状态 ----------

    def rows(self) -> list[Locator]:
        return self.by_test_id(self.ROW).all()

    def row_count(self) -> int:
        return self.by_test_id(self.ROW).count()

    def names(self) -> list[str]:
        return [cell.inner_text().strip() for cell in self.by_test_id(self.CELL_NAME).all()]

    def total_text(self) -> str:
        return self.text(self.TOTAL)

    def page_info(self) -> str:
        return self.text(self.PAGE_INFO)

    def is_next_disabled(self) -> bool:
        return self.by_test_id(self.NEXT).is_disabled()

    def is_prev_disabled(self) -> bool:
        return self.by_test_id(self.PREV).is_disabled()

    # ---------- 用户动作（每次动作后等待渲染完成）----------

    def _render_seq(self) -> int:
        return int(self.page.evaluate("() => window.__renderSeq || 0"))

    def _wait_render_done(self, prev_seq: int) -> None:
        self.page.wait_for_function("s => (window.__renderSeq || 0) > s", arg=prev_seq)

    def search(self, keyword: str) -> "InventoryPage":
        prev = self._render_seq()
        self.fill(self.SEARCH, keyword)
        self._wait_render_done(prev)
        return self

    def sort_by_name(self) -> "InventoryPage":
        prev = self._render_seq()
        self.click(self.SORT_NAME)
        self._wait_render_done(prev)
        return self

    def go_next_page(self) -> "InventoryPage":
        prev = self._render_seq()
        self.click(self.NEXT)
        self._wait_render_done(prev)
        return self

    def go_prev_page(self) -> "InventoryPage":
        prev = self._render_seq()
        self.click(self.PREV)
        self._wait_render_done(prev)
        return self
