"""可运行的 REST 靶场服务：用户管理系统。

用 Python 标准库 http.server 实现，零额外依赖。
它严格按 sample/openapi.json 和 api_prd.md 的行为响应，供生成的接口脚本真实调用。

启动：
    python mock_server.py            # 默认 8000 端口
    python mock_server.py 8001       # 指定端口

故意埋入的缺陷（供测试发现，见 PRD）：
    - 修改用户时，合法的 11 位手机号若以 0 开头（如 "01312345678"）会被错误拒绝，
      返回 400。按规则它应被接受——这是等待测试发现的目标缺陷。
"""
import json
import re
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

# 内存数据库：id -> {username, password, phone}
USERS: dict[int, dict] = {}
NEXT_ID = [1]
LOCK = threading.Lock()

PHONE_RE = re.compile(r"^[0-9]{11}$")


def _json(obj: dict) -> bytes:
    return json.dumps(obj, ensure_ascii=False).encode("utf-8")


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass  # 静默日志，避免测试输出噪音

    def _send(self, status: int, obj: dict):
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.end_headers()
        self.wfile.write(_json(obj))

    def _body(self) -> dict:
        length = int(self.headers.get("Content-Length", 0))
        if not length:
            return {}
        try:
            return json.loads(self.rfile.read(length))
        except Exception:
            return {}

    def _user_id_from_path(self):
        # 路径形如 /users/123
        parts = self.path.strip("/").split("/")
        if len(parts) >= 2 and parts[0] == "users":
            return parts[1]
        return None

    # ---------- 注册 ----------
    def do_POST(self):
        if self.path == "/users/register":
            body = self._body()
            username = body.get("username", "")
            password = body.get("password", "")
            phone = body.get("phone", "")

            if not (2 <= len(username) <= 20):
                return self._send(400, {"code": 400, "message": "username length invalid"})
            if not (6 <= len(password) <= 20):
                return self._send(400, {"code": 400, "message": "password length invalid"})
            if not PHONE_RE.match(phone):
                return self._send(400, {"code": 400, "message": "phone invalid"})

            with LOCK:
                for u in USERS.values():
                    if u["username"] == username or u["phone"] == phone:
                        return self._send(409, {"code": 409, "message": "user already exists"})
                uid = NEXT_ID[0]
                NEXT_ID[0] += 1
                USERS[uid] = {"username": username, "password": password, "phone": phone}
            return self._send(201, {"code": 0, "message": "register success", "data": {"id": uid}})

        if self.path == "/users/login":
            body = self._body()
            username = body.get("username", "")
            password = body.get("password", "")
            if not username or not password:
                return self._send(400, {"code": 400, "message": "missing fields"})
            with LOCK:
                found = any(
                    u["username"] == username and u["password"] == password
                    for u in USERS.values()
                )
            if not found:
                return self._send(401, {"code": 401, "message": "invalid credentials"})
            return self._send(200, {"code": 0, "message": "login success", "data": {"token": "mock-token"}})

        return self._send(404, {"code": 404, "message": "not found"})

    # ---------- 查询 ----------
    def do_GET(self):
        uid_str = self._user_id_from_path()
        if uid_str is not None and self.path.startswith("/users/"):
            try:
                uid = int(uid_str)
            except ValueError:
                return self._send(404, {"code": 404, "message": "user not found"})
            with LOCK:
                u = USERS.get(uid)
            if not u:
                return self._send(404, {"code": 404, "message": "user not found"})
            # 绝不返回 password
            return self._send(200, {
                "code": 0,
                "data": {"id": uid, "username": u["username"], "phone": u["phone"]},
            })
        return self._send(404, {"code": 404, "message": "not found"})

    # ---------- 修改 ----------
    def do_PUT(self):
        uid_str = self._user_id_from_path()
        if uid_str is not None and self.path.startswith("/users/"):
            try:
                uid = int(uid_str)
            except ValueError:
                return self._send(404, {"code": 404, "message": "user not found"})
            body = self._body()
            phone = body.get("phone", "")

            # BUG（故意）：前导零被去掉后仍通过校验并保存
            normalized = phone.lstrip("0") if phone.startswith("0") else phone
            if not PHONE_RE.match(normalized):
                return self._send(400, {"code": 400, "message": "phone invalid"})

            with LOCK:
                if uid not in USERS:
                    return self._send(404, {"code": 404, "message": "user not found"})
                for other_id, u in USERS.items():
                    if other_id != uid and u["phone"] == normalized:
                        return self._send(409, {"code": 409, "message": "phone already used"})
                USERS[uid]["phone"] = normalized  # 前导零丢失的缺陷
            return self._send(200, {"code": 0, "message": "update success"})
        return self._send(404, {"code": 404, "message": "not found"})

    # ---------- 删除 ----------
    def do_DELETE(self):
        uid_str = self._user_id_from_path()
        if uid_str is not None and self.path.startswith("/users/"):
            try:
                uid = int(uid_str)
            except ValueError:
                return self._send(404, {"code": 404, "message": "user not found"})
            with LOCK:
                if uid not in USERS:
                    return self._send(404, {"code": 404, "message": "user not found"})
                del USERS[uid]
            return self._send(200, {"code": 0, "message": "delete success"})
        return self._send(404, {"code": 404, "message": "not found"})


def start_server(port: int = 8000) -> ThreadingHTTPServer:
    """在后台线程启动服务，返回 server 对象（调用 shutdown() 可停止）。"""
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
    print(f"靶场服务已启动：http://127.0.0.1:{port}")
    print("按 Ctrl+C 停止")
    try:
        ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()
    except KeyboardInterrupt:
        print("\n已停止")
