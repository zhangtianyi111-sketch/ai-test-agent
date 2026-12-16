"""页面元素解析模块：从 Web 靶场提取 data-testid 元素清单，作为 UI 自动化的定位契约。

只做轻量提取（正则），不引入 BeautifulSoup，保持零额外依赖。
"""
import re

import web_server


def extract_testids(html: str = None) -> list[dict]:
    """提取页面上所有 data-testid 元素，返回 [{testid, tag, text}]。"""
    html = html if html is not None else web_server.PAGE
    elements = []
    # 匹配带 data-testid 的标签，取标签名、testid、标签内文本
    pattern = r"<(\w+)[^>]*data-testid=[\"']([^\"']+)[\"'][^>]*>([^<]*)"
    for tag, testid, text in re.findall(pattern, html):
        elements.append({
            "testid": testid,
            "tag": tag,
            "text": text.strip(),
        })
    return elements


if __name__ == "__main__":
    for e in extract_testids():
        print(f"  {e['testid']:20} <{e['tag']}> {e['text']}")
