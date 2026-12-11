"""接口客户端：requests.Session 封装 + 统一日志 + Allure 附件。

设计原则
--------
1. 一个 ApiClient 实例 = 一个会话（复用连接、持有 token）；
2. 业务方法（login/create_user...）只写"路径和参数"，不写断言 —— 断言留给用例，
   这样同一个接口可以按不同场景反复断言，客户端不会写死判断逻辑；
3. 每次请求自动 attach 到 Allure，报告里能直接看到请求/响应原文，排查不用翻日志。
"""

from __future__ import annotations

import time
from typing import Any

import requests

from framework.utils.logger import get_logger

try:  # Allure 为可选依赖：没装也能跑，只是没有附件
    import allure
except ImportError:  # pragma: no cover
    allure = None  # type: ignore[assignment]


def _attach(title: str, content: str, attachment_type: Any = None) -> None:
    if allure is None:
        return
    try:
        allure.attach(content, name=title, attachment_type=attachment_type or allure.attachment_type.TEXT)
    except Exception:  # noqa: BLE001 - 报告附件失败绝不能影响用例执行
        pass


class ApiClient:
    def __init__(self, base_url: str, timeout: int = 15, token: str | None = None) -> None:
        if not base_url:
            raise ValueError("base_url 不能为空，请检查 config.yaml 或 QA_API_BASE_URL")
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.token = token
        self.session = requests.Session()
        self.log = get_logger("api")

    # ---------- 基础能力 ----------

    @property
    def headers(self) -> dict[str, str]:
        headers = {"Accept": "application/json", "Content-Type": "application/json"}
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        return headers

    def request(self, method: str, path: str, **kwargs: Any) -> requests.Response:
        url = f"{self.base_url}{path}" if path.startswith("/") else f"{self.base_url}/{path}"
        params = kwargs.get("params")
        body = kwargs.get("json")

        started = time.perf_counter()
        resp = self.session.request(
            method=method.upper(),
            url=url,
            headers=self.headers,
            timeout=self.timeout,
            **kwargs,
        )
        cost_ms = (time.perf_counter() - started) * 1000

        self.log.info("%-6s %s -> %s (%.0f ms)", method.upper(), url, resp.status_code, cost_ms)
        self._attach_exchange(method, url, params, body, resp, cost_ms)
        return resp

    def get(self, path: str, **kwargs: Any) -> requests.Response:
        return self.request("GET", path, **kwargs)

    def post(self, path: str, **kwargs: Any) -> requests.Response:
        return self.request("POST", path, **kwargs)

    def put(self, path: str, **kwargs: Any) -> requests.Response:
        return self.request("PUT", path, **kwargs)

    def delete(self, path: str, **kwargs: Any) -> requests.Response:
        return self.request("DELETE", path, **kwargs)

    # ---------- 业务能力 ----------

    def login(self, username: str, password: str) -> str:
        """登录并缓存 token，返回 token。失败时直接抛断言，避免后续用例拿到脏状态。"""
        resp = self.post("/api/auth/login", json={"username": username, "password": password})
        if resp.status_code != 200:
            raise AssertionError(f"登录失败：{resp.status_code} {resp.text[:300]}")
        self.token = resp.json()["token"]
        self.log.info("登录成功：%s", username)
        return self.token

    def logout(self) -> None:
        self.token = None

    def health(self) -> requests.Response:
        return self.get("/api/health")

    def list_users(self, **params: Any) -> requests.Response:
        return self.get("/api/users", params={k: v for k, v in params.items() if v is not None})

    def get_user(self, user_id: int) -> requests.Response:
        return self.get(f"/api/users/{user_id}")

    def create_user(self, payload: dict[str, Any]) -> requests.Response:
        return self.post("/api/users", json=payload)

    def update_user(self, user_id: int, payload: dict[str, Any]) -> requests.Response:
        return self.put(f"/api/users/{user_id}", json=payload)

    def delete_user(self, user_id: int) -> requests.Response:
        return self.delete(f"/api/users/{user_id}")

    # ---------- 内部 ----------

    def _attach_exchange(
        self,
        method: str,
        url: str,
        params: Any,
        body: Any,
        resp: requests.Response,
        cost_ms: float,
    ) -> None:
        request_text = (
            f"{method.upper()} {url}\n"
            f"params: {params}\n"
            f"payload: {body}\n"
            f"token: {'已携带' if self.token else '无'}"
        )
        response_text = (
            f"status: {resp.status_code}\n"
            f"耗时: {cost_ms:.0f} ms\n"
            f"body: {resp.text[:2000]}"
        )
        _attach("请求", request_text)
        _attach("响应", response_text)
