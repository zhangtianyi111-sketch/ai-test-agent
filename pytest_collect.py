"""轻量 pytest 插件：收集每条用例的结果到 JSON 文件。

避免引入 pytest-json-report 等第三方依赖，保持零额外依赖。
通过命令行 --collect-report=路径 指定输出文件。
"""
import json

_COLLECT_RESULTS = []


def pytest_addoption(parser):
    parser.addoption("--collect-report", action="store", default=None)
    parser.addoption("--screenshot-dir", action="store", default=None)


def pytest_configure(config):
    config._collect_path = config.getoption("--collect-report")
    config._screenshot_dir = config.getoption("--screenshot-dir")
    _COLLECT_RESULTS.clear()


def pytest_runtest_logreport(report):
    if report.when != "call":
        return
    outcome = "passed" if report.passed else ("failed" if report.failed else "skipped")
    longrepr = ""
    if report.failed:
        longrepr = str(report.longreprtext)[-600:]
    _COLLECT_RESULTS.append({
        "name": report.nodeid.split("::")[-1],
        "outcome": outcome,
        "duration_ms": round(report.duration * 1000, 1),
        "message": longrepr,
    })


import pytest


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    """UI 用例失败时自动截图：从 funcargs 拿到 page fixture，截当前页面。

    只对含 page fixture 的用例生效，接口测试无 page fixture 时自动跳过。
    """
    outcome = yield
    report = outcome.get_result()
    if report.when == "call" and report.failed:
        page = item.funcargs.get("page")
        if page is not None:
            try:
                import os
                shot_dir = getattr(item.config, "_screenshot_dir", None)
                if shot_dir:
                    os.makedirs(shot_dir, exist_ok=True)
                    page.screenshot(path=os.path.join(shot_dir, f"{item.name}.png"))
            except Exception:
                pass


def pytest_sessionfinish(session, exitstatus):
    path = getattr(session.config, "_collect_path", None)
    if not path:
        return
    results = _COLLECT_RESULTS
    passed = sum(1 for r in results if r["outcome"] == "passed")
    failed = sum(1 for r in results if r["outcome"] == "failed")
    summary = {
        "total": len(results),
        "passed": passed,
        "failed": failed,
        "pass_rate": round(passed / len(results) * 100, 1) if results else 0,
        "results": results,
    }
    with open(path, "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
