"""生成模块：调用 DeepSeek 把文档块转成结构化测试用例。

核心设计：
1. 使用 OpenAI 兼容 SDK 调用 DeepSeek（换模型时几乎不用改代码）。
2. response_format=json_object 强制模型输出 JSON。
3. 输出用 Pydantic 校验，失败自动重试并把错误反馈给模型。
4. mock 模式：不花钱就能跑通全流程，方便先验证链路。
"""
import json
import os

import config
from models import CaseGroup, TestCase

PROMPT_PATH = os.path.join(os.path.dirname(__file__), "prompts", "testcase_prompt.txt")
MAX_RETRY = 3


def load_prompt() -> str:
    with open(PROMPT_PATH, "r", encoding="utf-8") as f:
        return f.read()


def _build_client():
    """创建 OpenAI 兼容客户端，指向 DeepSeek。"""
    from openai import OpenAI

    return OpenAI(
        api_key=config.DEEPSEEK_API_KEY,
        base_url=config.DEEPSEEK_BASE_URL,
    )


def _extract_json(raw: str) -> str:
    """清理模型输出：去掉可能残留的 markdown 代码块标记。"""
    raw = raw.strip()
    if raw.startswith("```"):
        raw = raw.strip("`")
        if raw.lower().startswith("json"):
            raw = raw[4:]
    return raw.strip()


def generate_for_chunk(chunk: str) -> CaseGroup:
    """把一个文档块转成用例组；mock 模式返回假数据。"""
    if config.USE_MOCK:
        return _mock_generate(chunk)

    config.validate_for_real_call()
    client = _build_client()
    prompt = load_prompt().replace("{content}", chunk)

    last_error = None
    for attempt in range(1, MAX_RETRY + 1):
        try:
            resp = client.chat.completions.create(
                model=config.DEEPSEEK_MODEL,
                messages=[{"role": "user", "content": prompt}],
                response_format={"type": "json_object"},
                temperature=0.2,
            )
            content = _extract_json(resp.choices[0].message.content)
            data = json.loads(content)
            group = CaseGroup(**data)
            if not group.cases:
                raise ValueError("模型返回的用例列表为空")
            return group
        except Exception as e:
            last_error = e
            print(f"  [重试 {attempt}/{MAX_RETRY}] 生成或校验失败：{e}")
            # 把错误信息反馈给模型，引导它修正
            prompt = load_prompt().replace("{content}", chunk)
            prompt += f"\n\n上一次输出有问题：{e}\n请修正后重新输出正确的 JSON。"

    raise RuntimeError(f"该文档块连续 {MAX_RETRY} 次生成失败：{last_error}")


def _mock_generate(chunk: str) -> CaseGroup:
    """零成本假数据，用于在没有 API Key 时验证整条流水线是否通畅。"""
    feature_line = next((l for l in chunk.split("\n") if l.startswith("#")), "示例功能点")
    feature = feature_line.lstrip("#").strip() or "示例功能点"
    cases = [
        TestCase(
            title=f"{feature}-主流程成功",
            module=feature,
            precondition="用户已登录，系统正常运行",
            steps=["进入功能页面", "输入合法数据", "点击提交"],
            expected=["提交成功", "页面提示操作成功"],
            priority="P0", type="正常",
        ),
        TestCase(
            title=f"{feature}-必填项为空",
            module=feature,
            precondition="用户已登录",
            steps=["进入功能页面", "必填项留空", "点击提交"],
            expected=["提交失败", "提示必填项不能为空"],
            priority="P1", type="异常",
        ),
    ]
    return CaseGroup(feature=feature, cases=cases)
