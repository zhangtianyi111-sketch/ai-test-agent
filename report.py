"""报告模块：把执行结果汇总成 Markdown 和 HTML 报告。"""
import os
from datetime import datetime


def generate(result: dict, output_dir: str, prefix: str = "api_report",
             title: str = "接口自动化测试报告") -> tuple[str, str]:
    """生成 Markdown 和 HTML 两份报告，返回它们的文件路径。

    prefix 区分接口/UI 报告，title 是报告标题。
    """
    os.makedirs(output_dir, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    md_path = os.path.join(output_dir, f"{prefix}_{ts}.md")
    html_path = os.path.join(output_dir, f"{prefix}_{ts}.html")

    total = result["total"]
    passed = result["passed"]
    failed = result["failed"]
    rate = result["pass_rate"]

    # ---------- Markdown ----------
    md = [
        f"# {title}",
        "",
        f"生成时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        "",
        "## 概览",
        "",
        f"| 指标 | 数值 |",
        f"|---|---|",
        f"| 用例总数 | {total} |",
        f"| 通过 | {passed} |",
        f"| 失败 | {failed} |",
        f"| 通过率 | {rate}% |",
        "",
        "## 用例明细",
        "",
        "| 用例 | 结果 | 耗时(ms) |",
        "|---|---|---|",
    ]
    for r in result["results"]:
        icon = "✅" if r["outcome"] == "passed" else "❌"
        md.append(f"| {r['name']} | {icon} {r['outcome']} | {r['duration_ms']} |")
    md.append("")
    if failed:
        md += ["## 失败详情", ""]
        for r in result["results"]:
            if r["outcome"] == "failed":
                md += [f"### {r['name']}", "", "```", r["message"], "```", ""]
    with open(md_path, "w", encoding="utf-8") as f:
        f.write("\n".join(md))

    # ---------- HTML ----------
    rows = ""
    for r in result["results"]:
        ok = r["outcome"] == "passed"
        badge = ('<span style="color:#1a7f37;background:#eafaed;padding:2px 8px;border-radius:10px">通过</span>'
                 if ok else '<span style="color:#b42318;background:#fef3f2;padding:2px 8px;border-radius:10px">失败</span>')
        err = ""
        if not ok and r["message"]:
            err = f'<div style="color:#b42318;font-family:monospace;font-size:12px;margin-top:6px;white-space:pre-wrap">{_esc(r["message"])}</div>'
        rows += (f'<tr><td style="padding:10px;border-bottom:1px solid #eee">{_esc(r["name"])}</td>'
                 f'<td style="padding:10px;border-bottom:1px solid #eee">{badge}{err}</td>'
                 f'<td style="padding:10px;border-bottom:1px solid #eee;color:#666">{r["duration_ms"]}</td></tr>')

    rate_color = "#1a7f37" if rate >= 80 else "#b42318"
    html = f"""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8"><title>{title}</title></head>
<body style="font-family:-apple-system,PingFang SC,sans-serif;max-width:900px;margin:40px auto;color:#1a1a1a">
<h1 style="font-size:22px">{title}</h1>
<p style="color:#666">生成时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
<div style="display:flex;gap:16px;margin:24px 0">
<div style="flex:1;border:1px solid #e5e5e5;border-radius:10px;padding:16px"><div style="color:#666;font-size:13px">用例总数</div><div style="font-size:28px">{total}</div></div>
<div style="flex:1;border:1px solid #e5e5e5;border-radius:10px;padding:16px"><div style="color:#666;font-size:13px">通过</div><div style="font-size:28px;color:#1a7f37">{passed}</div></div>
<div style="flex:1;border:1px solid #e5e5e5;border-radius:10px;padding:16px"><div style="color:#666;font-size:13px">失败</div><div style="font-size:28px;color:#b42318">{failed}</div></div>
<div style="flex:1;border:1px solid #e5e5e5;border-radius:10px;padding:16px"><div style="color:#666;font-size:13px">通过率</div><div style="font-size:28px;color:{rate_color}">{rate}%</div></div>
</div>
<h2 style="font-size:16px">用例明细</h2>
<table style="width:100%;border-collapse:collapse;font-size:13px">
<thead><tr style="background:#fafafa;text-align:left"><th style="padding:10px;border-bottom:1px solid #ddd">用例</th><th style="padding:10px;border-bottom:1px solid #ddd">结果</th><th style="padding:10px;border-bottom:1px solid #ddd">耗时(ms)</th></tr></thead>
<tbody>{rows}</tbody></table>
</body></html>"""
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(html)

    return md_path, html_path


def _esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
