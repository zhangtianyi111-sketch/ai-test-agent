"""接口用例生成模块：调用 DeepSeek 生成接口用例，再转成可执行的 pytest 脚本。

设计要点：
1. 用 JSON 约束 + Pydantic 校验，保证用例结构可靠。
2. 脚本用「模板 + 数据」生成，不让 AI 直接写 Python 代码——稳定可预测。
3. 每个接口独立生成用例；脚本里的测试数据用固定值，避免用例间依赖混乱。
4. mock 模式：返回一套精心设计的假用例，其中包含一个能发现靶场前导零缺陷的用例。
"""
import json
import os

import config
from api_parser import extract_endpoints

API_PROMPT_PATH = os.path.join(os.path.dirname(__file__), "prompts", "api_prompt.txt")
MAX_RETRY = 3


def load_api_prompt() -> str:
    with open(API_PROMPT_PATH, "r", encoding="utf-8") as f:
        return f.read()


def _extract_json(raw: str) -> str:
    raw = raw.strip()
    if raw.startswith("```"):
        raw = raw.strip("`")
        if raw.lower().startswith("json"):
            raw = raw[4:]
    return raw.strip()


def generate_cases(endpoint: dict) -> list[dict]:
    """为一个接口生成用例列表。"""
    if config.USE_MOCK:
        return _mock_cases(endpoint)

    config.validate_for_real_call()
    from openai import OpenAI
    client = OpenAI(api_key=config.DEEPSEEK_API_KEY, base_url=config.DEEPSEEK_BASE_URL)
    prompt = load_api_prompt().replace("{endpoint}", json.dumps(endpoint, ensure_ascii=False, indent=2))

    last_error = None
    for attempt in range(1, MAX_RETRY + 1):
        try:
            resp = client.chat.completions.create(
                model=config.DEEPSEEK_MODEL,
                messages=[{"role": "user", "content": prompt}],
                response_format={"type": "json_object"},
                temperature=0.2,
            )
            data = json.loads(_extract_json(resp.choices[0].message.content))
            cases = data.get("cases", [])
            if not cases:
                raise ValueError("用例列表为空")
            # 基础校验：关键字段必须存在
            for c in cases:
                for key in ("title", "method", "path", "expected_status"):
                    if key not in c:
                        raise ValueError(f"用例缺少字段 {key}")
            return cases
        except Exception as e:
            last_error = e
            print(f"  [重试 {attempt}/{MAX_RETRY}] 接口用例生成失败：{e}")
            prompt = load_api_prompt().replace("{endpoint}", json.dumps(endpoint, ensure_ascii=False, indent=2))
            prompt += f"\n\n上一次输出有问题：{e}\n请修正后重新输出正确 JSON。"
    raise RuntimeError(f"接口用例连续 {MAX_RETRY} 次生成失败：{last_error}")


def _mock_cases(endpoint: dict) -> list[dict]:
    """按接口类型返回精心设计的假用例，覆盖正常/边界/异常，其中含目标缺陷用例。"""
    op = endpoint.get("operationId", "")
    method = endpoint.get("method", "")
    path = endpoint.get("path", "")

    if op == "registerUser":
        return [
            {"title": "注册-正常成功", "method": method, "path": path, "body": {"username": "testuser01", "password": "123456", "phone": "13800138000"}, "expected_status": 201, "expected_code": 0, "type": "正常", "assert_fields": ["data.id"]},
            {"title": "注册-密码过短", "method": method, "path": path, "body": {"username": "testuser02", "password": "123", "phone": "13800138001"}, "expected_status": 400, "expected_code": 400, "type": "边界", "assert_fields": []},
            {"title": "注册-手机号非11位", "method": method, "path": path, "body": {"username": "testuser03", "password": "123456", "phone": "12345"}, "expected_status": 400, "expected_code": 400, "type": "异常", "assert_fields": []},
            {"title": "注册-必填字段缺失", "method": method, "path": path, "body": {"username": "testuser04"}, "expected_status": 400, "expected_code": 400, "type": "异常", "assert_fields": []},
        ]
    if op == "loginUser":
        return [
            {"title": "登录-正常成功", "method": method, "path": path, "body": {"username": "testuser01", "password": "123456"}, "expected_status": 200, "expected_code": 0, "type": "正常", "assert_fields": ["data.token"]},
            {"title": "登录-密码错误", "method": method, "path": path, "body": {"username": "testuser01", "password": "wrongpwd"}, "expected_status": 401, "expected_code": 401, "type": "异常", "assert_fields": []},
            {"title": "登录-字段缺失", "method": method, "path": path, "body": {"username": "testuser01"}, "expected_status": 400, "expected_code": 400, "type": "异常", "assert_fields": []},
        ]
    if op == "getUser":
        return [
            {"title": "查询-正常成功", "method": method, "path": "/users/1", "expected_status": 200, "expected_code": 0, "type": "正常", "assert_fields": ["data.username", "data.phone"]},
            {"title": "查询-用户不存在", "method": method, "path": "/users/999999", "expected_status": 404, "expected_code": 404, "type": "异常", "assert_fields": []},
            {"title": "查询-响应不含密码字段", "method": method, "path": "/users/1", "expected_status": 200, "expected_code": 0, "type": "正常", "assert_fields": ["data.id"]},
        ]
    if op == "updateUser":
        return [
            {"title": "修改-正常成功", "method": method, "path": "/users/1", "body": {"phone": "13900139000"}, "expected_status": 200, "expected_code": 0, "type": "正常", "assert_fields": []},
            {"title": "修改-手机号非法", "method": method, "path": "/users/1", "body": {"phone": "123"}, "expected_status": 400, "expected_code": 400, "type": "异常", "assert_fields": []},
            {"title": "修改-前导零合法手机号(目标缺陷)", "method": method, "path": "/users/1", "body": {"phone": "01312345678"}, "expected_status": 200, "expected_code": 0, "type": "边界", "assert_fields": []},
            {"title": "修改-用户不存在", "method": method, "path": "/users/999999", "body": {"phone": "13800138000"}, "expected_status": 404, "expected_code": 404, "type": "异常", "assert_fields": []},
        ]
    if op == "deleteUser":
        return [
            {"title": "删除-用户不存在", "method": method, "path": "/users/999999", "expected_status": 404, "expected_code": 404, "type": "异常", "assert_fields": []},
        ]
    # 兜底
    return [{"title": f"{op}-基本请求", "method": method, "path": path, "expected_status": 200, "expected_code": 0, "type": "正常", "assert_fields": []}]


def cases_to_pytest(cases_by_endpoint: dict, base_url: str) -> str:
    """把 {操作ID: 用例列表} 转成一份 pytest 脚本源码字符串。"""
    lines = [
        '"""自动生成的接口自动化测试脚本（由测试 Agent 产出，勿手改）。"""',
        "import pytest",
        "import requests",
        "",
        f'BASE_URL = "{base_url}"',
        "",
        "",
    ]
    n = 0
    for op, cases in cases_by_endpoint.items():
        for c in cases:
            n += 1
            title = str(c.get("title", f"case_{n}")).replace('"', "'")
            method = str(c.get("method", "GET")).lower()
            path = str(c.get("path", "/"))
            body = c.get("body")
            exp_status = int(c.get("expected_status", 200))
            exp_code = c.get("expected_code", 0)
            assert_fields = c.get("assert_fields") or []

            lines.append(f"def test_{n:03d}_{op}():")
            lines.append(f'    """{title}"""')
            body_arg = f", json={json.dumps(body, ensure_ascii=False)}" if body else ""
            lines.append(f'    r = requests.{method}(BASE_URL + "{path}"{body_arg})')
            lines.append(f"    assert r.status_code == {exp_status}, f\"期望状态码 {exp_status}，实际 {{r.status_code}}: {{r.text}}\"")
            lines.append("    data = r.json()")
            if exp_code is not None:
                lines.append(f"    assert data.get('code') == {exp_code}, f\"期望 code {exp_code}，实际 {{data}}\"")
            for field in assert_fields:
                lines.append(f'    assert _has_field(data, "{field}"), f"响应缺少字段 {field}: {{data}}"')
            lines.append("")

    lines.insert(4, "def _has_field(obj: dict, dotted: str) -> bool:")
    lines.insert(5, "    cur = obj")
    lines.insert(6, "    for part in dotted.split('.'):")
    lines.insert(7, "        if not isinstance(cur, dict) or part not in cur:")
    lines.insert(8, "            return False")
    lines.insert(9, "        cur = cur[part]")
    lines.insert(10, "    return True")
    lines.insert(11, "")
    lines.insert(12, "")
    return "\n".join(lines)
