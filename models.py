"""用例数据结构：用 Pydantic 定义并校验大模型返回的 JSON。

这是保证「生成结果可用」的关键一环：
大模型偶尔会漏字段、写错类型，Pydantic 会立刻发现，触发重试，
而不是让脏数据悄悄流到最终的用例表里。
"""
from pydantic import BaseModel, Field, field_validator


class TestCase(BaseModel):
    title: str
    module: str = ""
    precondition: str = ""
    steps: list[str] = Field(default_factory=list)
    expected: list[str] = Field(default_factory=list)
    priority: str = "P1"
    type: str = "正常"

    @field_validator("priority")
    @classmethod
    def check_priority(cls, v: str) -> str:
        v = str(v).strip().upper()
        if v not in ("P0", "P1", "P2"):
            return "P1"  # 非法值降级为 P1，避免因一个字段毁掉整条用例
        return v

    @field_validator("type")
    @classmethod
    def check_type(cls, v: str) -> str:
        v = str(v).strip()
        return v if v in ("正常", "边界", "异常") else "正常"

    @field_validator("steps", "expected")
    @classmethod
    def clean_list(cls, v: list) -> list:
        return [str(item).strip() for item in v if str(item).strip()]


class CaseGroup(BaseModel):
    """一个文档块生成的用例集合。"""
    feature: str = "未命名功能点"
    cases: list[TestCase] = Field(default_factory=list)
