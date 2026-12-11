"""接口用例：认证模块（含数据驱动）。"""

from __future__ import annotations

import allure
import pytest

from framework.utils import assert_error_code, assert_json_field, assert_status, case_id, load_cases

pytestmark = [pytest.mark.api]


@allure.epic("接口自动化")
@allure.feature("认证")
class TestAuth:
    @allure.story("健康检查")
    @allure.title("服务健康检查返回 ok")
    @pytest.mark.smoke
    def test_health(self, api_client):
        resp = api_client.health()

        assert_status(resp, 200)
        assert_json_field(resp, "status", "ok")
        assert_json_field(resp, "service", "mock-qa-server")

    @allure.story("登录")
    @pytest.mark.smoke
    @pytest.mark.ddt
    @pytest.mark.parametrize("case", load_cases("api/login_cases.yaml"), ids=case_id)
    def test_login(self, api_client, case):
        allure.dynamic.title(f'{case["id"]} {case["title"]}')
        allure.dynamic.description(
            f'账号：{case["username"]!r}　期望状态码：{case["expect_status"]}'
        )

        resp = api_client.post(
            "/api/auth/login",
            json={"username": case["username"], "password": case["password"]},
        )

        assert_status(resp, case["expect_status"])

        if case.get("expect_code"):
            assert_error_code(resp, case["expect_code"])

        if case.get("expect_token"):
            token = resp.json().get("token", "")
            assert token.startswith("tok-"), f"token 格式不正确：{token!r}"

    @allure.story("鉴权")
    @allure.title("未携带 token 访问用户列表，返回 401")
    @pytest.mark.negative
    def test_access_without_token(self, api_client):
        resp = api_client.get("/api/users")

        assert_status(resp, 401)
        assert_error_code(resp, "UNAUTHORIZED")
