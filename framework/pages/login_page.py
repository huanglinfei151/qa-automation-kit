"""登录页对象。"""

from __future__ import annotations

from typing import TYPE_CHECKING

from framework.pages.base_page import BasePage

if TYPE_CHECKING:  # 仅用于类型提示，避免循环导入
    from framework.pages.inventory_page import InventoryPage


class LoginPage(BasePage):
    path = "/login.html"

    USERNAME = "username"
    PASSWORD = "password"
    SUBMIT = "login-btn"
    ERROR = "error-msg"

    def open(self) -> "LoginPage":
        super().open()
        self.wait_visible(self.SUBMIT)
        return self

    def login(self, username: str, password: str) -> "InventoryPage":
        """填入并提交；不判断结果，结果由用例断言（成功/失败都是有效的业务路径）。"""
        from framework.pages.inventory_page import InventoryPage

        self.fill(self.USERNAME, username)
        self.fill(self.PASSWORD, password)
        self.click(self.SUBMIT)
        return InventoryPage(self.page, self.base_url)

    def error_message(self) -> str:
        self.wait_visible(self.ERROR)
        return self.text(self.ERROR)

    def has_error(self) -> bool:
        return self.is_visible(self.ERROR)
