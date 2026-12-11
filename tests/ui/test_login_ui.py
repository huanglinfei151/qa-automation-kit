"""UI 用例：登录流程（数据驱动）。"""

from __future__ import annotations

import re

import allure
import pytest
from playwright.sync_api import expect

from framework.utils import case_id, load_cases

pytestmark = [pytest.mark.ui, pytest.mark.ddt]


@allure.epic("UI 自动化")
@allure.feature("登录页")
@pytest.mark.parametrize("case", load_cases("ui/login_cases.yaml"), ids=case_id)
def test_login_flow(page, login_page, case):
    allure.dynamic.title(f'{case["id"]} {case["title"]}')

    login_page.login(case["username"], case["password"])

    if case["expect"] == "redirect":
        expect(page).to_have_url(re.compile(r"/inventory\.html$"))
        token = page.evaluate("() => sessionStorage.getItem('qa_token')")
        assert token, "登录成功后应写入 token"
    else:
        error_box = page.get_by_test_id("error-msg")
        expect(error_box).to_be_visible()
        assert case["expect_message"] in error_box.inner_text()
