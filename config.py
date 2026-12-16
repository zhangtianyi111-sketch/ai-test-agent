"""全局配置：读取 .env 中的参数，供其他模块引用。"""
import os
from dotenv import load_dotenv

# 加载项目根目录下的 .env 文件
load_dotenv(os.path.join(os.path.dirname(__file__), ".env"))

DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY", "")
DEEPSEEK_BASE_URL = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com")
DEEPSEEK_MODEL = os.getenv("DEEPSEEK_MODEL", "deepseek-chat")

# mock 模式：不调用真实 API，用假数据跑通整个流程，方便零成本自测
USE_MOCK = os.getenv("USE_MOCK", "true").strip().lower() in ("true", "1", "yes")


def validate_for_real_call():
    """真正调用 API 前的配置检查，给出清晰报错。"""
    if not DEEPSEEK_API_KEY or DEEPSEEK_API_KEY.startswith("sk-你的"):
        raise ValueError(
            "未检测到有效的 DEEPSEEK_API_KEY。\n"
            "请复制 .env.example 为 .env，填入你的 DeepSeek API Key，"
            "并把 USE_MOCK 改为 false。"
        )
