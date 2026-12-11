"""本地 Mock 服务：一套代码同时提供 REST 接口与被测页面。

为什么自带 Mock 而不是直连真实系统
--------------------------------
1. 任何人 clone 下来即可跑通，不需要申请测试环境、不需要后端配合；
2. 用例结果稳定可复现（数据是固定种子），CI 上不会因为环境抖动变红；
3. 演示时把 config.yaml 的 base_url 换成客户环境即可，用例本身一行不改。

启动方式
--------
自动：pytest 夹具启动（随机端口，进程内线程）
手动：python -m mockserver.app --port 8000
      然后浏览器打开 http://127.0.0.1:8000/login.html
      演示账号 qa.admin / Passw0rd!

接口清单
--------
GET    /api/health
POST   /api/auth/login        {"username","password"}
POST   /api/auth/logout
GET    /api/users             ?page=&size=&q=&sort=&order=   （需 token）
POST   /api/users             {"name","email","role"}        （需 token）
GET    /api/users/{id}                                       （需 token）
PUT    /api/users/{id}                                       （需 token）
DELETE /api/users/{id}                                       （需 token）
"""

from __future__ import annotations

import argparse
import json
import mimetypes
import re
import threading
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

WEB_DIR = Path(__file__).resolve().parent / "web"

FIRST_NAMES = [
    "Alice", "Bob", "Carol", "David", "Emily", "Frank", "Grace", "Henry", "Iris", "Jack",
    "Kevin", "Lily", "Mike", "Nancy", "Oscar", "Peggy", "Queenie", "Ryan", "Sophia", "Tony",
    "Uma", "Victor", "Wendy", "Xavier", "Yolanda",
]
LAST_NAMES = [
    "Chen", "Li", "Wang", "Zhao", "Zhou", "Sun", "Wu", "Xu", "Ma", "Hu",
    "Gao", "Lin", "Tang", "He", "Guo", "Luo", "Zheng", "Liang", "Xie", "Song",
    "Cheng", "Pan", "Dai", "Fang", "Qiu",
]
ROLES = ("admin", "tester", "viewer")
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[A-Za-z]{2,}$")
CREDENTIALS = {"qa.admin": "Passw0rd!", "qa.viewer": "Viewer@123"}
MAX_PAGE_SIZE = 50


def _seed_users() -> list[dict[str, Any]]:
    users = []
    for idx, (first, last) in enumerate(zip(FIRST_NAMES, LAST_NAMES), start=1):
        users.append(
            {
                "id": idx,
                "name": f"{first} {last}",
                "email": f"{first.lower()}.{last.lower()}@example.com",
                "role": ROLES[(idx - 1) % len(ROLES)],
                "status": "inactive" if idx % 7 == 0 else "active",
            }
        )
    return users


class Store:
    """内存数据存储。每个 Server 实例一份，测试之间不会互相污染。"""

    def __init__(self) -> None:
        self.lock = threading.RLock()
        self.users: list[dict[str, Any]] = _seed_users()
        self.tokens: set[str] = set()
        self._next_id = len(self.users) + 1

    def reset(self) -> None:
        with self.lock:
            self.users = _seed_users()
            self.tokens.clear()
            self._next_id = len(self.users) + 1

    def find(self, user_id: int) -> dict[str, Any] | None:
        return next((u for u in self.users if u["id"] == user_id), None)

    def email_exists(self, email: str, exclude_id: int | None = None) -> bool:
        target = email.strip().lower()
        return any(
            u["email"].lower() == target and u["id"] != exclude_id for u in self.users
        )

    def add(self, name: str, email: str, role: str, status: str = "active") -> dict[str, Any]:
        with self.lock:
            user = {
                "id": self._next_id,
                "name": name,
                "email": email,
                "role": role,
                "status": status,
            }
            self._next_id += 1
            self.users.append(user)
            return dict(user)


class _MockHandler(BaseHTTPRequestHandler):
    store: Store  # 由 create_server() 注入

    # ---------- 基础设施 ----------

    def log_message(self, fmt: str, *args: Any) -> None:  # noqa: A003
        """关闭标准库默认的 stderr 访问日志，避免刷屏污染 pytest 输出。"""

    def _send(self, body: bytes, status: int = 200, content_type: str = "application/json; charset=utf-8") -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        if body:
            self.wfile.write(body)

    def _json(self, payload: Any, status: int = 200) -> None:
        self._send(json.dumps(payload, ensure_ascii=False).encode("utf-8"), status)

    def _error(self, status: int, code: str, message: str) -> None:
        self._json({"code": code, "message": message}, status)

    def _read_json(self) -> dict[str, Any]:
        try:
            length = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            length = 0
        raw = self.rfile.read(length) if length else b""
        if not raw:
            return {}
        try:
            data = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            return {}
        return data if isinstance(data, dict) else {}

    def _require_auth(self) -> bool:
        header = self.headers.get("Authorization", "")
        token = header[7:].strip() if header.lower().startswith("bearer ") else ""
        if not token or token not in self.store.tokens:
            self._error(401, "UNAUTHORIZED", "未登录或 token 已失效")
            return False
        return True

    # ---------- 静态资源 ----------

    def _serve_static(self, path: str) -> None:
        if path in ("/", "/index.html"):
            self.send_response(302)
            self.send_header("Location", "/login.html")
            self.send_header("Content-Length", "0")
            self.end_headers()
            return

        target = (WEB_DIR / path.lstrip("/")).resolve()
        if not str(target).startswith(str(WEB_DIR.resolve())) or not target.is_file():
            self._error(404, "NOT_FOUND", f"资源不存在：{path}")
            return

        content_type = mimetypes.guess_type(target.name)[0] or "application/octet-stream"
        if content_type.startswith("text/") or content_type in ("application/javascript",):
            content_type = f"{content_type}; charset=utf-8"
        self._send(target.read_bytes(), 200, content_type)

    # ---------- 业务 ----------

    @staticmethod
    def _paged(users: list[dict[str, Any]], query: dict[str, list[str]]) -> dict[str, Any]:
        keyword = (query.get("q", [""])[0] or "").strip().lower()
        if keyword:
            users = [
                u for u in users
                if keyword in u["name"].lower() or keyword in u["email"].lower()
            ]

        sort_key = query.get("sort", ["id"])[0]
        order = query.get("order", ["asc"])[0].lower()
        if sort_key in {"id", "name", "email", "role", "status"}:
            users = sorted(users, key=lambda u: u[sort_key], reverse=(order == "desc"))

        try:
            page = max(1, int(query.get("page", ["1"])[0]))
        except ValueError:
            page = 1
        try:
            size = min(MAX_PAGE_SIZE, max(1, int(query.get("size", ["10"])[0])))
        except ValueError:
            size = 10

        total = len(users)
        total_pages = max(1, (total + size - 1) // size)
        start = (page - 1) * size
        return {
            "items": users[start : start + size],
            "page": page,
            "size": size,
            "total": total,
            "total_pages": total_pages,
        }

    # ---------- 路由 ----------

    def do_GET(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        path, query = parsed.path, parse_qs(parsed.query)

        if path == "/api/health":
            self._json({"status": "ok", "service": "mock-qa-server", "total_users": len(self.store.users)})
            return

        if path == "/api/users":
            if not self._require_auth():
                return
            self._json(self._paged(list(self.store.users), query))
            return

        matched = re.fullmatch(r"/api/users/(\d+)", path)
        if matched:
            if not self._require_auth():
                return
            user = self.store.find(int(matched.group(1)))
            if user is None:
                self._error(404, "USER_NOT_FOUND", "用户不存在")
                return
            self._json(user)
            return

        if path.startswith("/api/"):
            self._error(404, "API_NOT_FOUND", f"接口不存在：{path}")
            return

        self._serve_static(path)

    def do_POST(self) -> None:  # noqa: N802
        path = urlparse(self.path).path

        if path == "/api/auth/login":
            body = self._read_json()
            username = str(body.get("username") or "").strip()
            password = str(body.get("password") or "")
            if not username or not password:
                self._error(400, "VALIDATION_ERROR", "用户名和密码不能为空")
                return
            if CREDENTIALS.get(username) != password:
                self._error(401, "AUTH_FAILED", "用户名或密码错误")
                return
            token = f"tok-{uuid.uuid4().hex[:16]}"
            with self.store.lock:
                self.store.tokens.add(token)
            self._json(
                {
                    "token": token,
                    "token_type": "Bearer",
                    "expires_in": 3600,
                    "user": {
                        "username": username,
                        "role": "admin" if username == "qa.admin" else "viewer",
                    },
                }
            )
            return

        if path == "/api/auth/logout":
            header = self.headers.get("Authorization", "")
            token = header[7:].strip() if header.lower().startswith("bearer ") else ""
            with self.store.lock:
                self.store.tokens.discard(token)
            self._json({"message": "已退出登录"})
            return

        if path == "/api/users":
            if not self._require_auth():
                return
            body = self._read_json()
            name = str(body.get("name") or "").strip()
            email = str(body.get("email") or "").strip()
            role = str(body.get("role") or "viewer").strip()

            if not name:
                self._error(400, "VALIDATION_ERROR", "姓名不能为空")
                return
            if not email:
                self._error(400, "VALIDATION_ERROR", "邮箱不能为空")
                return
            if not EMAIL_RE.match(email):
                self._error(400, "INVALID_EMAIL", "邮箱格式不正确")
                return
            if role not in ROLES:
                self._error(400, "INVALID_ROLE", f"角色必须是 {ROLES} 之一")
                return
            if self.store.email_exists(email):
                self._error(409, "EMAIL_EXISTS", "邮箱已存在")
                return
            self._json(self.store.add(name, email, role), 201)
            return

        if path.startswith("/api/"):
            self._error(404, "API_NOT_FOUND", f"接口不存在：{path}")
            return
        self._error(405, "METHOD_NOT_ALLOWED", "方法不允许")

    def do_PUT(self) -> None:  # noqa: N802
        path = urlparse(self.path).path
        matched = re.fullmatch(r"/api/users/(\d+)", path)
        if not matched:
            self._error(404, "API_NOT_FOUND", f"接口不存在：{path}")
            return
        if not self._require_auth():
            return

        user_id = int(matched.group(1))
        user = self.store.find(user_id)
        if user is None:
            self._error(404, "USER_NOT_FOUND", "用户不存在")
            return

        body = self._read_json()
        if "name" in body and not str(body["name"]).strip():
            self._error(400, "VALIDATION_ERROR", "姓名不能为空")
            return
        if "email" in body:
            email = str(body["email"]).strip()
            if not EMAIL_RE.match(email):
                self._error(400, "INVALID_EMAIL", "邮箱格式不正确")
                return
            if self.store.email_exists(email, exclude_id=user_id):
                self._error(409, "EMAIL_EXISTS", "邮箱已存在")
                return
        if "role" in body and body["role"] not in ROLES:
            self._error(400, "INVALID_ROLE", f"角色必须是 {ROLES} 之一")
            return

        with self.store.lock:
            for field in ("name", "email", "role", "status"):
                if field in body:
                    user[field] = body[field]
        self._json(dict(user))

    def do_DELETE(self) -> None:  # noqa: N802
        path = urlparse(self.path).path
        matched = re.fullmatch(r"/api/users/(\d+)", path)
        if not matched:
            self._error(404, "API_NOT_FOUND", f"接口不存在：{path}")
            return
        if not self._require_auth():
            return

        user_id = int(matched.group(1))
        with self.store.lock:
            user = self.store.find(user_id)
            if user is None:
                self._error(404, "USER_NOT_FOUND", "用户不存在")
                return
            self.store.users.remove(user)
        self.send_response(204)
        self.send_header("Content-Length", "0")
        self.end_headers()


def create_server(host: str = "127.0.0.1", port: int = 0) -> ThreadingHTTPServer:
    """创建并返回（尚未启动的）Server，port=0 表示由系统分配空闲端口。"""
    store = Store()
    handler = type("BoundMockHandler", (_MockHandler,), {"store": store})
    httpd = ThreadingHTTPServer((host, port), handler)
    httpd.daemon_threads = True
    httpd.store = store  # type: ignore[attr-defined]
    return httpd


def main() -> None:
    parser = argparse.ArgumentParser(description="启动本地 Mock 服务")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()

    httpd = create_server(args.host, args.port)
    base = f"http://{args.host}:{args.port}"
    print(f"Mock 服务已启动：{base}")
    print(f"  登录页：{base}/login.html")
    print(f"  用户列表：{base}/inventory.html")
    print("  账号：qa.admin / Passw0rd!    qa.viewer / Viewer@123")
    print("按 Ctrl+C 停止")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n已停止")


if __name__ == "__main__":
    main()
