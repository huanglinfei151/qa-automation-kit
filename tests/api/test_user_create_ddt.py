"""接口用例：创建用户参数校验（纯数据驱动，新增场景只改 YAML）。"""

from __future__ import annotations

from uuid import uuid4

import allure
import pytest

from framework.utils import (
    assert_error_code,
    assert_json_has_keys,
    assert_status,
    case_id,
    load_cases,
)

pytestmark = [pytest.mark.api, pytest.mark.ddt]


def _resolve_email(value: str) -> str:
    """YAML 中写 AUTO 时生成唯一邮箱，保证用例可重复执行。"""
    if value == "AUTO":
        return f"auto.{uuid4().hex[:8]}@example.com"
    return value


@allure.epic("接口自动化")
@allure.feature("用户管理-创建校验")
@pytest.mark.parametrize("case", load_cases("api/user_create_cases.yaml"), ids=case_id)
def test_create_user_validation(auth_client, case):
    allure.dynamic.title(f'{case["id"]} {case["title"]}')

    payload = {
        "name": case["name"],
        "email": _resolve_email(case["email"]),
        "role": case["role"],
    }

    resp = auth_client.create_user(payload)
    assert_status(resp, case["expect_status"])

    if case.get("expect_code"):
        assert_error_code(resp, case["expect_code"])

    if case["expect_status"] == 201:
        try:
            assert_json_has_keys(resp, ["id", "name", "email", "role", "status"])
        finally:
            # 用例自清理，避免污染后续用例的统计类断言
            auth_client.delete_user(resp.json()["id"])
