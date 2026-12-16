"""可运行的 Web 靶场：一个简单的登录页面。

用标准库 http.server 实现，零额外依赖。供生成的 Playwright 脚本真实操作。

启动：
    python web_server.py            # 默认 8080 端口

页面元素都带 data-testid 属性，供 UI 自动化稳定定位（工业界标准做法）。

故意埋入的缺陷（供测试发现）：
    - 密码错误时，页面提示文案写成 "用户名不存在"（应为 "密码错误"），
      与预期不符——这是等待 UI 自动化测试发现的目标缺陷。
"""
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

VALID_USER = "testuser"
VALID_PWD = "123456"

PAGE = """<!DOCTYPE html>
<html lang="zh-CN">
<head><meta charset="utf-8"><title>登录</title>
<style>
  body{font-family:-apple-system,PingFang SC,sans-serif;max-width:360px;margin:80px auto;color:#222}
  h1{font-size:20px}
  label{display:block;margin-top:16px;font-size:14px}
  input{width:100%;padding:10px;box-sizing:border-box;margin-top:6px;border:1px solid #ccc;border-radius:6px;font-size:14px}
  button{width:100%;margin-top:20px;padding:11px;background:#3358f4;color:#fff;border:none;border-radius:6px;font-size:15px;cursor:pointer}
  #message{margin-top:16px;font-size:14px;min-height:20px}
  .ok{color:#1a7f37}.err{color:#b42318}
  #welcome{margin-top:24px;padding:16px;background:#eafaed;border-radius:8px;display:none}
</style>
</head>
<body>
<h1>用户登录</h1>
<form id="loginForm">
  <label>用户名<input type="text" id="username" data-testid="username-input" name="username"></label>
  <label>密码<input type="password" id="password" data-testid="password-input" name="password"></label>
  <button type="submit" data-testid="login-button">登录</button>
</form>
<div id="message" data-testid="message"></div>
<div id="welcome" data-testid="welcome">
  <h2 data-testid="welcome-title">登录成功</h2>
  <p data-testid="welcome-user"></p>
</div>
<script>
document.getElementById('loginForm').addEventListener('submit', function(e){
  e.preventDefault();
  const u = document.getElementById('username').value.trim();
  const p = document.getElementById('password').value.trim();
  const msg = document.getElementById('message');
  const welcome = document.getElementById('welcome');
  msg.textContent = ''; msg.className = '';
  welcome.style.display = 'none';
  if (!u || !p) {
    msg.textContent = '用户名和密码不能为空'; msg.className = 'err'; return;
  }
  if (u === 'testuser' && p === '123456') {
    welcome.style.display = 'block';
    document.querySelector('[data-testid=welcome-user]').textContent = '欢迎，' + u;
  } else if (u !== 'testuser') {
    // BUG（故意）：用户名错时提示"用户名不存在"（这个是对的）
    msg.textContent = '用户名不存在'; msg.className = 'err';
  } else {
    // BUG（故意）：密码错时应提示"密码错误"，却错误地写成"用户名不存在"
    msg.textContent = '用户名不存在'; msg.className = 'err';
  }
});
</script>
</body>
</html>"""


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(PAGE.encode("utf-8"))


def start_server(port: int = 8080) -> ThreadingHTTPServer:
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8080
    print(f"Web 靶场已启动：http://127.0.0.1:{port}")
    print("按 Ctrl+C 停止")
    try:
        ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()
    except KeyboardInterrupt:
        print("\n已停止")
