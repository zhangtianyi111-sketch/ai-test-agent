"""轻量 pytest 插件：收集每条用例的结果到 JSON 文件。

避免引入 pytest-json-report 等第三方依赖，保持零额外依赖。
通过命令行 --collect-report=路径 指定输出文件。
"""
import json

_COLLECT_RESULTS = []


def pytest_addoption(parser):
    parser.addoption("--collect-report", action="store", default=None)


def pytest_configure(config):
    config._collect_path = config.getoption("--collect-report")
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
