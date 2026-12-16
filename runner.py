"""执行器：启动靶场 → 运行 pytest → 解析结果。"""
import json
import os
import subprocess
import sys
import time

import requests

import mock_server

PORT = 8765


def _wait_ready(base_url: str, timeout: float = 5.0):
    """等待靶场服务就绪。"""
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            requests.get(base_url + "/users/999999", timeout=0.5)
            return True
        except Exception:
            time.sleep(0.1)
    return False


def _prepare_data(base_url: str):
    """准备基础数据：创建一个 id=1 的用户供查询/修改用例使用。

    注意用与注册用例不同的用户名/手机号，避免占用 testuser01 导致注册用例误报 409。
    注册用例成功后会成为 id=2，登录用例使用 testuser01 依然命中。
    """
    requests.post(base_url + "/users/register", json={
        "username": "seeduser", "password": "123456", "phone": "13700137000",
    })


def run(script_path: str, report_json_path: str) -> dict:
    """启动靶场、准备数据、执行 pytest，返回汇总结果。"""
    base_url = f"http://127.0.0.1:{PORT}"
    server = mock_server.start_server(PORT)
    try:
        if not _wait_ready(base_url):
            raise RuntimeError("靶场服务启动失败")
        _prepare_data(base_url)

        # 运行 pytest，输出 JSON 报告供解析（用 pytest-json-report 太重，改用自定义插件）
        plugin = os.path.join(os.path.dirname(__file__), "pytest_collect.py")
        result = subprocess.run(
            [sys.executable, "-m", "pytest", script_path, "-q",
             "-p", "pytest_collect", f"--collect-report={report_json_path}"],
            cwd=os.path.dirname(__file__),
            capture_output=True, text=True, timeout=120,
        )
        print(result.stdout.strip())
        if result.returncode not in (0, 1):  # 1 = 有用例失败，属正常
            print(result.stderr.strip())

        with open(report_json_path, "r", encoding="utf-8") as f:
            report = json.load(f)
        return report
    finally:
        server.shutdown()
