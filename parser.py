"""文档解析模块：读取 PRD 文档（txt / md / docx），清洗文本并切块。

为什么要切块：
    PRD 往往很长，一次性塞给大模型会超出上下文长度、且容易丢失细节。
    这里按章节标题优先、字符数上限兜底的方式切成小块，逐块生成用例。
"""
import os
import re

# 默认每块最大字符数（留出余量给提示词和用例输出）
DEFAULT_CHUNK_SIZE = 2500


def read_document(path: str) -> str:
    """根据文件后缀读取文本内容，支持 .txt / .md / .docx。"""
    if not os.path.exists(path):
        raise FileNotFoundError(f"找不到文档：{path}")

    ext = os.path.splitext(path)[1].lower()
    if ext in (".txt", ".md"):
        with open(path, "r", encoding="utf-8") as f:
            return f.read()
    elif ext == ".docx":
        return _read_docx(path)
    else:
        raise ValueError(f"暂不支持的文件类型：{ext}，请使用 .txt / .md / .docx")


def _read_docx(path: str) -> str:
    """读取 Word 文档正文，并按段落拼接（保留标题层级语义）。"""
    try:
        from docx import Document
    except ImportError:
        raise ImportError("读取 docx 需要安装 python-docx：pip install python-docx")

    doc = Document(path)
    lines = []
    for para in doc.paragraphs:
        text = para.text.strip()
        if not text:
            continue
        # 利用样式名识别标题，转成 markdown 风格的 #，方便后续按标题切块
        style = (para.style.name or "").lower()
        if style.startswith("heading"):
            level_match = re.search(r"\d+", style)
            level = int(level_match.group()) if level_match else 2
            lines.append("#" * min(level, 6) + " " + text)
        else:
            lines.append(text)
    return "\n".join(lines)


def clean_text(text: str) -> str:
    """清洗文本：去掉多余空行、行尾空格、不可见字符。"""
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"[ \t]+$", "", text, flags=re.MULTILINE)  # 行尾空格
    text = re.sub(r"\n{3,}", "\n\n", text)                    # 连续空行压成两个
    return text.strip()


def split_into_chunks(text: str, chunk_size: int = DEFAULT_CHUNK_SIZE) -> list[str]:
    """把长文档切成若干块。

    策略：
        1. 优先在标题（# 开头）处切分，保证一个功能点尽量完整；
        2. 单个章节超过上限时，再按段落 / 换行硬切。
    """
    text = clean_text(text)
    lines = text.split("\n")
    chunks: list[str] = []
    current: list[str] = []
    current_len = 0

    for line in lines:
        is_heading = bool(re.match(r"^#{1,6}\s", line))
        line_len = len(line) + 1

        # 遇到新标题且当前块已有内容：先结算上一块
        if is_heading and current and current_len + line_len > chunk_size:
            chunks.append("\n".join(current).strip())
            current, current_len = [], 0

        # 当前块加这一行会超限：先结算，再放入（若单行本身超长则单独成块）
        if current and current_len + line_len > chunk_size:
            chunks.append("\n".join(current).strip())
            current, current_len = [], 0

        current.append(line)
        current_len += line_len

    if current:
        chunks.append("\n".join(current).strip())

    return [c for c in chunks if c]


if __name__ == "__main__":
    # 简单自测
    sample = "# 登录\n用户名密码登录\n\n# 注册\n手机号注册"
    for i, chunk in enumerate(split_into_chunks(sample), 1):
        print(f"--- 块 {i} ---\n{chunk}\n")
