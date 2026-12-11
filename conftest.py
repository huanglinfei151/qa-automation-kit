"""pytest 根配置。

- 注册 framework/fixtures/plugins.py 中的夹具为全局插件
- 失败时自动截图并附加到 Allure 报告
- 保证 reports/ 目录存在（CI 冷启动时目录不存在会报错）
"""

from __future__ import annotations

from pathlib import Path

import pytest

pytest_plugins = ["framework.fixtures.plugins"]

ROOT = Path(__file__).resolve().parent
for _sub in ("reports", "reports/allure-results", "reports/logs"):
    (ROOT / _sub).mkdir(parents=True, exist_ok=True)


@pytest.hookimpl(wrapper=True, tryfirst=True)
def pytest_runtest_makereport(item: pytest.Item, call: pytest.CallInfo):
    report = yield

    if report.when == "call" and report.failed:
        page = item.funcargs.get("page")
        if page is not None:
            try:
                import allure

                allure.attach(
                    page.screenshot(),
                    name="失败截图",
                    attachment_type=allure.attachment_type.PNG,
                )
            except Exception:  # noqa: BLE001 - 截图失败不能掩盖真实的用例失败
                pass

    return report
