"""入口程序：PRD 文档 → 测试用例表。

用法：
    python main.py sample/prd_sample.md
    python main.py /path/to/你的需求文档.docx
"""
import csv
import os
import sys
from datetime import datetime

import config
import parser as doc_parser
from generator import generate_for_chunk

OUTPUT_DIR = os.path.join(os.path.dirname(__file__), "output")


def export_csv(groups, path: str):
    """导出 CSV，方便用 Excel 打开人工核对（保留人工卡点）。"""
    header = ["用例ID", "功能点", "用例标题", "所属模块", "前置条件", "测试步骤", "预期结果", "优先级", "类型"]
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(header)
        idx = 1
        for group in groups:
            for case in group.cases:
                writer.writerow([
                    f"TC-{idx:03d}",
                    group.feature,
                    case.title,
                    case.module,
                    case.precondition,
                    "\n".join(f"{i}. {s}" for i, s in enumerate(case.steps, 1)),
                    "\n".join(f"{i}. {e}" for i, e in enumerate(case.expected, 1)),
                    case.priority,
                    case.type,
                ])
                idx += 1
    return idx - 1


def export_markdown(groups, path: str):
    """导出 Markdown 表格，便于在文档工具里查看。"""
    lines = ["# 测试用例\n"]
    idx = 1
    for group in groups:
        lines.append(f"## {group.feature}\n")
        lines.append("| 用例ID | 标题 | 优先级 | 类型 | 步骤 | 预期结果 |")
        lines.append("|---|---|---|---|---|---|")
        for case in group.cases:
            steps = "<br>".join(f"{i}. {s}" for i, s in enumerate(case.steps, 1))
            expected = "<br>".join(f"{i}. {e}" for i, e in enumerate(case.expected, 1))
            lines.append(
                f"| TC-{idx:03d} | {case.title} | {case.priority} | {case.type} | {steps} | {expected} |"
            )
            idx += 1
        lines.append("")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    return idx - 1


def main():
    if len(sys.argv) < 2:
        print("用法：python main.py <PRD文档路径>")
        sys.exit(1)

    doc_path = sys.argv[1]
    mode = "MOCK（假数据，不花钱）" if config.USE_MOCK else "真实调用 DeepSeek"
    print(f"当前模式：{mode}\n")

    # 1. 读取并切块
    text = doc_parser.read_document(doc_path)
    chunks = doc_parser.split_into_chunks(text)
    print(f"文档已切分为 {len(chunks)} 个块\n")

    # 2. 逐块生成用例
    groups = []
    for i, chunk in enumerate(chunks, 1):
        print(f"[{i}/{len(chunks)}] 正在生成用例...")
        group = generate_for_chunk(chunk)
        groups.append(group)
        print(f"  ✓ 功能点「{group.feature}」生成 {len(group.cases)} 条用例")

    # 3. 导出结果（人工校验卡点：只出表，不自动往下跑）
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    csv_path = os.path.join(OUTPUT_DIR, f"cases_{stamp}.csv")
    md_path = os.path.join(OUTPUT_DIR, f"cases_{stamp}.md")
    count = export_csv(groups, csv_path)
    export_markdown(groups, md_path)

    print(f"\n完成！共生成 {count} 条测试用例。")
    print(f"CSV：{csv_path}")
    print(f"MD ：{md_path}")
    print("\n请人工核对用例质量后，再进入下一步（接口自动化）。")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("用法：python main.py <PRD文档路径>")
        sys.exit(1)
    main()
