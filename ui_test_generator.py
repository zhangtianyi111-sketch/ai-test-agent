"""UI 脚本生成模块：把第一步的 PRD 用例转成 Playwright 脚本。

设计要点：
1. AI 负责把自然语言步骤映射成「动作序列」（fill/click/assert），只输出 JSON。
2. 定位符强制来自 data-testid 契约，不让 AI 编造选择器——这是脚本稳定的根本。
3. 脚本用模板拼装，不让 AI 直接写 Python 代码。
4. mock 模式：返回一套精心设计的动作序列，含一个能发现靶场"密码错误提示文案"缺陷的用例。
"""
import json
import os

import config
import web_parser

UI_PROMPT_PATH = os.path.join(os.path.dirname(__file__), "prompts", "ui_prompt.txt")
MAX_RETRY = 3

# 第一步 sample PRD 的用例（正常登录 / 必填项为空），作为默认输入
DEFAULT_CASES = [
    {"title": "登录-正常成功", "steps": ["进入登录页", "输入合法用户名和密码", "点击登录"],
     "expected": ["登录成功", "显示欢迎信息"]},
    {"title": "登录-必填项为空", "steps": ["进入登录页", "用户名密码留空", "点击登录"],
     "expected": ["提示不能为空"]},
    {"title": "登录-密码错误", "steps": ["进入登录页", "输入正确用户名和错误密码", "点击登录"],
     "expected": ["提示密码错误"]},
]


def load_ui_prompt() -> str:
    with open(UI_PROMPT_PATH, "r", encoding="utf-8") as f:
        return f.read()


def _extract_json(raw: str) -> str:
    raw = raw.strip()
    if raw.startswith("```"):
        raw = raw.strip("`")
        if raw.lower().startswith("json"):
            raw = raw[4:]
    return raw.strip()


def generate_actions(case: dict, elements: list[dict]) -> dict:
    """把一条用例转成动作序列。"""
    if config.USE_MOCK:
        return _mock_actions(case)

    config.validate_for_real_call()
    from openai import OpenAI
    client = OpenAI(api_key=config.DEEPSEEK_API_KEY, base_url=config.DEEPSEEK_BASE_URL)
    prompt = load_ui_prompt()
    prompt = prompt.replace("{elements}", json.dumps(elements, ensure_ascii=False, indent=2))
    prompt = prompt.replace("{case}", json.dumps(case, ensure_ascii=False, indent=2))

    valid_testids = {e["testid"] for e in elements}
    allowed = {"fill", "click", "assert_visible", "assert_text"}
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
            actions = data.get("actions", [])
            if not actions:
                raise ValueError("动作序列为空")
            for a in actions:
                if a.get("type") not in allowed:
                    raise ValueError(f"非法动作类型 {a.get('type')}")
                if a.get("target") not in valid_testids:
                    raise ValueError(f"编造了不存在的元素 {a.get('target')}")
            return data
        except Exception as e:
            last_error = e
            print(f"  [重试 {attempt}/{MAX_RETRY}] UI 动作生成失败：{e}")
            prompt = load_ui_prompt()
            prompt = prompt.replace("{elements}", json.dumps(elements, ensure_ascii=False, indent=2))
            prompt = prompt.replace("{case}", json.dumps(case, ensure_ascii=False, indent=2))
            prompt += f"\n\n上一次输出有问题：{e}\n请修正后重新输出正确 JSON。"
    raise RuntimeError(f"UI 动作连续 {MAX_RETRY} 次生成失败：{last_error}")


def _mock_actions(case: dict) -> dict:
    """按用例标题返回精心设计的动作序列，含目标缺陷用例。"""
    title = case.get("title", "")
    if "正常" in title:
        return {"title": title, "actions": [
            {"type": "fill", "target": "username-input", "value": "testuser"},
            {"type": "fill", "target": "password-input", "value": "123456"},
            {"type": "click", "target": "login-button"},
            {"type": "assert_visible", "target": "welcome"},
            {"type": "assert_text", "target": "welcome-title", "value": "登录成功"},
        ]}
    if "必填" in title or "为空" in title:
        return {"title": title, "actions": [
            {"type": "click", "target": "login-button"},
            {"type": "assert_text", "target": "message", "value": "不能为空"},
        ]}
    if "密码错误" in title:
        # 目标缺陷：期望提示"密码错误"，靶场实际提示"用户名不存在"
        return {"title": title, "actions": [
            {"type": "fill", "target": "username-input", "value": "testuser"},
            {"type": "fill", "target": "password-input", "value": "wrongpwd"},
            {"type": "click", "target": "login-button"},
            {"type": "assert_text", "target": "message", "value": "密码错误"},
        ]}
    return {"title": title, "actions": [
        {"type": "click", "target": "login-button"},
        {"type": "assert_visible", "target": "message"},
    ]}


def actions_to_pytest(cases_actions: list[dict], base_url: str, screenshot_dir: str) -> str:
    """把动作序列列表转成一份 pytest + Playwright 脚本源码。"""
    lines = [
        '"""自动生成的 UI 自动化测试脚本（由测试 Agent 产出，勿手改）。"""',
        "import os",
        "import pytest",
        "from playwright.sync_api import sync_playwright",
        "",
        f'BASE_URL = "{base_url}"',
        f'SCREENSHOT_DIR = r"{screenshot_dir}"',
        "os.makedirs(SCREENSHOT_DIR, exist_ok=True)",
        "",
        "",
        "@pytest.fixture",
        "def page():",
        "    with sync_playwright() as p:",
        "        b = p.chromium.launch(channel='chrome', headless=True)",
        "        pg = b.new_page()",
        "        pg.goto(BASE_URL)",
        "        yield pg",
        "        b.close()",
        "",
        "",
    ]
    n = 0
    for ca in cases_actions:
        n += 1
        title = str(ca.get("title", f"case_{n}")).replace('"', "'")
        lines.append(f"def test_{n:03d}_ui(page):")
        lines.append(f'    """{title}"""')
        for a in ca.get("actions", []):
            t = a.get("type")
            target = str(a.get("target", ""))
            value = str(a.get("value", ""))
            if t == "fill":
                lines.append(f'    page.get_by_test_id("{target}").fill("{value}")')
            elif t == "click":
                lines.append(f'    page.get_by_test_id("{target}").click()')
            elif t == "assert_visible":
                lines.append(f'    assert page.get_by_test_id("{target}").is_visible(), "元素不可见: {target}"')
            elif t == "assert_text":
                lines.append(f'    assert "{value}" in page.get_by_test_id("{target}").inner_text(), "文本不含 {value}"')
        lines.append("")
    return "\n".join(lines)
