"""接口用例：用户管理（分页、详情、增删改查全链路）。"""

from __future__ import annotations

from uuid import uuid4

import allure
import pytest

from framework.utils import (
    assert_error_code,
    assert_json_field,
    assert_json_has_keys,
    assert_status,
)

pytestmark = [pytest.mark.api]


@allure.epic("接口自动化")
@allure.feature("用户管理")
class TestUserList:
    @allure.story("列表分页")
    @allure.title("默认分页：第1页10条，共25条3页")
    @pytest.mark.smoke
    def test_default_pagination(self, auth_client):
        resp = auth_client.list_users()

        assert_status(resp, 200)
        assert_json_has_keys(resp, ["items", "page", "size", "total", "total_pages"])

        payload = resp.json()
        assert payload["page"] == 1, f"期望第1页，实际 {payload['page']}"
        assert payload["size"] == 10, f"期望每页10条，实际 {payload['size']}"
        assert payload["total"] == 25, f"期望总数25，实际 {payload['total']}"
        assert payload["total_pages"] == 3, f"期望3页，实际 {payload['total_pages']}"
        assert len(payload["items"]) == 10, "第1页应有10条数据"

    @allure.story("列表分页")
    @allure.title("末页只有5条数据")
    def test_last_page(self, auth_client):
        resp = auth_client.list_users(page=3)

        assert_status(resp, 200)
        payload = resp.json()
        assert payload["page"] == 3
        assert len(payload["items"]) == 5, f"末页应为5条，实际 {len(payload['items'])}"

    @allure.story("列表排序")
    @allure.title("按姓名倒序，首条为 Yolanda Qiu")
    def test_sort_by_name_desc(self, auth_client):
        resp = auth_client.list_users(sort="name", order="desc")

        assert_status(resp, 200)
        first = resp.json()["items"][0]
        assert first["name"] == "Yolanda Qiu", f"倒序首条应为 Yolanda Qiu，实际 {first['name']}"

    @allure.story("列表搜索")
    @allure.title("按关键字 Alice Chen 搜索，仅命中1条")
    def test_search(self, auth_client):
        resp = auth_client.list_users(q="Alice Chen")

        assert_status(resp, 200)
        payload = resp.json()
        assert payload["total"] == 1, f"应命中1条，实际 {payload['total']}"
        assert payload["items"][0]["name"] == "Alice Chen"


@allure.epic("接口自动化")
@allure.feature("用户管理")
class TestUserCrud:
    @allure.story("详情")
    @allure.title("查询存在的用户返回完整字段")
    def test_get_detail(self, auth_client):
        resp = auth_client.get_user(1)

        assert_status(resp, 200)
        assert_json_has_keys(resp, ["id", "name", "email", "role", "status"])
        assert_json_field(resp, "id", 1)

    @allure.story("详情")
    @allure.title("查询不存在的用户返回 404 USER_NOT_FOUND")
    @pytest.mark.negative
    def test_get_not_found(self, auth_client):
        resp = auth_client.get_user(999999)

        assert_status(resp, 404)
        assert_error_code(resp, "USER_NOT_FOUND")

    @allure.story("增删改查")
    @allure.title("创建→查询→修改→删除→再查询404 全链路")
    @pytest.mark.smoke
    def test_full_lifecycle(self, auth_client):
        email = f"crud.{uuid4().hex[:8]}@example.com"

        with allure.step("创建用户"):
            created = auth_client.create_user({"name": "CRUD 用户", "email": email, "role": "tester"})
            assert_status(created, 201)
            user_id = created.json()["id"]
            assert_json_field(created, "email", email)

        with allure.step("查询刚创建的用户"):
            detail = auth_client.get_user(user_id)
            assert_status(detail, 200)
            assert_json_field(detail, "name", "CRUD 用户")

        with allure.step("修改姓名与角色"):
            updated = auth_client.update_user(user_id, {"name": "CRUD 用户-已更新", "role": "admin"})
            assert_status(updated, 200)
            assert_json_field(updated, "name", "CRUD 用户-已更新")
            assert_json_field(updated, "role", "admin")

        with allure.step("删除用户返回 204"):
            deleted = auth_client.delete_user(user_id)
            assert_status(deleted, 204)

        with allure.step("确认删除后查询返回 404"):
            gone = auth_client.get_user(user_id)
            assert_status(gone, 404)
            assert_error_code(gone, "USER_NOT_FOUND")

    @allure.story("删除")
    @allure.title("删除不存在的用户返回 404")
    @pytest.mark.negative
    def test_delete_not_found(self, auth_client):
        resp = auth_client.delete_user(999999)

        assert_status(resp, 404)
        assert_error_code(resp, "USER_NOT_FOUND")
