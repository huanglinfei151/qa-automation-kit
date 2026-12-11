"""断言封装。

为什么不用裸 assert：
1. 失败信息必须自带上下文（状态码、响应体片段），否则排查要去翻日志；
2. 断言语义化后，报告里一眼能看出是"状态码错"还是"字段值错"。
"""

from __future__ import annotations

from typing import Any

import requests

_MAX_BODY = 600


def _snippet(resp: requests.Response) -> str:
    try:
        body = resp.text
    except Exception:  # noqa: BLE001
        return "<无法读取响应体>"
    return body[:_MAX_BODY] + ("...(截断)" if len(body) > _MAX_BODY else "")


def assert_status(resp: requests.Response, expected: int | tuple[int, ...]) -> None:
    assert resp.status_code == expected, (
        f"状态码不符：期望 {expected}，实际 {resp.status_code}\n"
        f"URL: {resp.request.method} {resp.url}\n响应体: {_snippet(resp)}"
    )


def assert_json_field(resp: requests.Response, key: str, expected: Any, *, path: str = "") -> None:
    try:
        payload = resp.json()
    except ValueError:
        raise AssertionError(f"响应不是合法 JSON，无法校验 {key}\n响应体: {_snippet(resp)}")

    actual = payload.get(key) if isinstance(payload, dict) else None
    assert actual == expected, (
        f"字段 '{path or key}' 不符：期望 {expected!r}，实际 {actual!r}\n"
        f"完整响应: {_snippet(resp)}"
    )


def assert_json_has_keys(resp: requests.Response, keys: list[str]) -> None:
    payload = resp.json()
    assert isinstance(payload, dict), f"响应不是 JSON 对象：{_snippet(resp)}"
    missing = [k for k in keys if k not in payload]
    assert not missing, f"响应缺少字段 {missing}\n完整响应: {_snippet(resp)}"


def assert_error_code(resp: requests.Response, code: str) -> None:
    """校验业务错误码（约定错误响应体为 {"code": "...", "message": "..."}）。"""
    try:
        payload = resp.json()
    except ValueError:
        raise AssertionError(f"错误响应不是合法 JSON\n响应体: {_snippet(resp)}")
    actual = payload.get("code") if isinstance(payload, dict) else None
    assert actual == code, f"错误码不符：期望 {code!r}，实际 {actual!r}\n完整响应: {_snippet(resp)}"
