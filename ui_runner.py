"""UI 执行器：启动 Web 靶场 → 运行 pytest + Playwright → 解析结果。"""
import json
import os
import subprocess
import sys
import time

import requests

import web_server

PORT = 8080


def _wait_ready(base_url: str, timeout: float = 5.0):
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            requests.get(base_url, timeout=0.5)
            return True
        except Exception:
            time.sleep(0.1)
    return False


def run(script_path: str, report_json_path: str, screenshot_dir: str) -> dict:
    base_url = f"http://127.0.0.1:{PORT}"
    server = web_server.start_server(PORT)
    try:
        if not _wait_ready(base_url):
            raise RuntimeError("Web 靶场启动失败")

        plugin = os.path.join(os.path.dirname(__file__), "pytest_collect.py")
        result = subprocess.run(
            [sys.executable, "-m", "pytest", script_path, "-q",
             "-p", "pytest_collect", f"--collect-report={report_json_path}",
             f"--screenshot-dir={screenshot_dir}"],
            cwd=os.path.dirname(__file__),
            capture_output=True, text=True, timeout=180,
        )
        print(result.stdout.strip())
        if result.returncode not in (0, 1):
            print(result.stderr.strip())

        with open(report_json_path, "r", encoding="utf-8") as f:
            return json.load(f)
    finally:
        server.shutdown()
