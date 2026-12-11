"""UI 用例：用户列表页（首屏、分页、搜索、排序）。"""

from __future__ import annotations

import allure
import pytest
from playwright.sync_api import expect

pytestmark = [pytest.mark.ui]


@allure.epic("UI 自动化")
@allure.feature("用户列表页")
class TestInventoryUI:
    @allure.story("首屏加载")
    @allure.title("首屏加载10条，共25条/3页，上一页禁用")
    @pytest.mark.smoke
    def test_first_page(self, page, inventory_page):
        expect(page.get_by_test_id("user-row")).to_have_count(10)
        expect(page.get_by_test_id("total-count")).to_have_text("共 25 条")
        expect(page.get_by_test_id("page-info")).to_have_text("第 1 / 3 页")

        assert inventory_page.is_prev_disabled() is True, "第1页「上一页」应禁用"
        assert inventory_page.is_next_disabled() is False, "第1页「下一页」应可用"

    @allure.story("分页")
    @allure.title("连续翻两页到末页：5条数据，下一页禁用")
    def test_pagination_to_last_page(self, page, inventory_page):
        inventory_page.go_next_page().go_next_page()

        expect(page.get_by_test_id("user-row")).to_have_count(5)
        expect(page.get_by_test_id("page-info")).to_have_text("第 3 / 3 页")
        assert inventory_page.is_next_disabled() is True, "末页「下一页」应禁用"

    @allure.story("搜索")
    @allure.title("搜索 Alice：仅命中1条 Alice Chen")
    def test_search_hit(self, page, inventory_page):
        inventory_page.search("Alice")

        expect(page.get_by_test_id("user-row")).to_have_count(1)
        expect(page.get_by_test_id("cell-name")).to_have_text("Alice Chen")
        expect(page.get_by_test_id("page-info")).to_have_text("第 1 / 1 页")

    @allure.story("搜索")
    @allure.title("搜索不存在的关键字：展示空状态，0条数据")
    @pytest.mark.negative
    def test_search_miss(self, page, inventory_page):
        inventory_page.search("zzz-not-exist")

        expect(page.get_by_test_id("user-row")).to_have_count(0)
        expect(page.get_by_test_id("empty-row")).to_be_visible()
        expect(page.get_by_test_id("total-count")).to_have_text("共 0 条")

    @allure.story("排序")
    @allure.title("点击姓名排序：由正序切换为倒序，首条变为 Yolanda Qiu")
    def test_sort_toggle(self, page, inventory_page):
        expect(page.get_by_test_id("cell-name").first).to_have_text("Alice Chen")

        inventory_page.sort_by_name()

        expect(page.get_by_test_id("cell-name").first).to_have_text("Yolanda Qiu")
