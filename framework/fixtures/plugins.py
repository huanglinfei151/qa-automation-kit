"""pytest 夹具集中定义。

通过根目录 conftest.py 的 pytest_plugins 注册为全局插件，
用例里直接用夹具名，不需要 import。
"""

from __future__ import annotations

import threading
from types import SimpleNamespace
from typing import Any, Iterator

import pytest

from framework.api.client import ApiClient
from framework.config import Settings, get_settings
from framework.pages.inventory_page import InventoryPage
from framework.pages.login_page import LoginPage
from framework.utils.logger import get_logger
from mockserver.app import create_server

log = get_logger("fixtures")


# ============================================================
# 配置与浏览器
# ============================================================


@pytest.fixture(scope="session")
def settings() -> Settings:
    cfg = get_settings()
    log.info("运行配置：%s", cfg.describe())
    return cfg


@pytest.fixture(scope="session")
def browser_type_launch_args(pytestconfig: Any) -> dict[str, Any]:
    """覆盖 pytest-playwright 默认值：无头模式由 config.yaml / QA_HEADLESS 控制。"""
    try:
        headed = bool(pytestconfig.getoption("--headed"))
    except Exception:  # noqa: BLE001
        headed = False
    return {"headless": bool(get_settings().headless) and not headed}


@pytest.fixture(scope="session")
def browser_name(pytestconfig: Any, settings: Settings) -> str:
    """命令行 --browser 优先，否则用 config.yaml 的 browser。"""
    try:
        cli = pytestconfig.getoption("--browser")
    except Exception:  # noqa: BLE001
        cli = None
    if cli and cli != "chromium":
        return cli
    return settings.browser or "chromium"


# ============================================================
# 被测目标
# ============================================================


@pytest.fixture(scope="session")
def mock_server() -> Iterator[SimpleNamespace]:
    """进程内启动 Mock 服务，端口由系统分配，会话结束自动关闭。"""
    httpd = create_server()
    thread = threading.Thread(
        target=httpd.serve_forever,
        kwargs={"poll_interval": 0.1},
        daemon=True,
        name="mock-qa-server",
    )
    thread.start()

    host, port = httpd.server_address[0], httpd.server_address[1]
    base_url = f"http://{host}:{port}"
    log.info("Mock 服务已启动：%s", base_url)

    yield SimpleNamespace(base_url=base_url, store=httpd.store)

    httpd.shutdown()
    httpd.server_close()
    log.info("Mock 服务已停止")


@pytest.fixture(scope="session")
def target(settings: Settings, mock_server: SimpleNamespace) -> SimpleNamespace:
    """被测目标地址。

    - QA_ENV=mock（默认）或 api_base_url 为 :0  → 使用本地 Mock 服务
    - 其他环境                                  → 使用 config.yaml 中配置的真实地址
    """
    if settings.env == "mock" or not settings.api_base_url or settings.api_base_url.endswith(":0"):
        return SimpleNamespace(api_url=mock_server.base_url, ui_url=mock_server.base_url, mode="mock")

    log.info("使用真实环境：%s", settings.env)
    return SimpleNamespace(api_url=settings.api_base_url, ui_url=settings.ui_base_url, mode="live")


# ============================================================
# 接口客户端
# ============================================================


@pytest.fixture(scope="session")
def api_client(target: SimpleNamespace, settings: Settings) -> ApiClient:
    """未登录客户端，用于验证鉴权、登录等场景。"""
    return ApiClient(target.api_url, timeout=settings.timeout)


@pytest.fixture(scope="session")
def auth_client(target: SimpleNamespace, settings: Settings) -> ApiClient:
    """已登录客户端，用于业务接口用例。"""
    client = ApiClient(target.api_url, timeout=settings.timeout)
    client.login(settings.username, settings.password)
    return client


# ============================================================
# 页面对象
# ============================================================


@pytest.fixture
def login_page(page: Any, target: SimpleNamespace) -> LoginPage:
    """已打开登录页（未登录状态）。"""
    return LoginPage(page, target.ui_url).open()


@pytest.fixture
def inventory_page(login_page: LoginPage, settings: Settings) -> InventoryPage:
    """已完成登录并加载用户列表页。"""
    return login_page.login(settings.username, settings.password).wait_loaded()
