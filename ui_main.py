"""UI 自动化入口：PRD 用例 → 动作序列 → Playwright 脚本 → 执行 → 报告。

一键运行：
    python ui_main.py

流程：
    提取页面元素契约 → 复用第一步用例 → AI 生成动作序列 → 转成 Playwright 脚本
    → 启动 Web 靶场执行 → 产出报告（失败自动截图）
"""
import os

import config
import report
import ui_runner
import ui_test_generator as gen
import web_parser

BASE = os.path.dirname(__file__)
OUTPUT_DIR = os.path.join(BASE, "output")
SCREENSHOT_DIR = os.path.join(OUTPUT_DIR, "screenshots")
SCRIPT_PATH = os.path.join(OUTPUT_DIR, "generated_ui_tests.py")
RESULT_JSON = os.path.join(OUTPUT_DIR, "_ui_result.json")


def main():
    print("=" * 50)
    print("UI 自动化 Agent")
    mode = "MOCK 假数据（零成本）" if config.USE_MOCK else f"真实模型 {config.DEEPSEEK_MODEL}"
    print(f"模式：{mode}")
    print("=" * 50)

    # 1. 提取页面元素契约
    print("\n[1/5] 提取页面元素定位契约...")
    elements = web_parser.extract_testids()
    print(f"      提取到 {len(elements)} 个 data-testid 元素")

    # 2. 复用第一步 PRD 用例
    print("\n[2/5] 载入第一步 PRD 用例...")
    cases = gen.DEFAULT_CASES
    print(f"      载入 {len(cases)} 条用例：{[c['title'] for c in cases]}")

    # 3. AI 生成动作序列
    print("\n[3/5] 生成 UI 操作步骤...")
    cases_actions = []
    for case in cases:
        actions = gen.generate_actions(case, elements)
        cases_actions.append(actions)
        print(f"      {actions['title']}: {len(actions['actions'])} 个动作")

    # 4. 转成 Playwright 脚本
    print("\n[4/5] 生成 Playwright 脚本...")
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    base_url = f"http://127.0.0.1:{ui_runner.PORT}"
    script = gen.actions_to_pytest(cases_actions, base_url, SCREENSHOT_DIR)
    with open(SCRIPT_PATH, "w", encoding="utf-8") as f:
        f.write(script)
    print(f"      脚本：{SCRIPT_PATH}")

    # 5. 执行 + 报告
    print("\n[5/5] 启动 Web 靶场执行测试...")
    result = ui_runner.run(SCRIPT_PATH, RESULT_JSON, SCREENSHOT_DIR)
    print(f"      执行 {result['total']} 条：通过 {result['passed']} / 失败 {result['failed']}"
          f" / 通过率 {result['pass_rate']}%")

    md_path, html_path = report.generate(
        result, OUTPUT_DIR, prefix="ui_report", title="UI 自动化测试报告")

    print("\n" + "=" * 50)
    print("完成！")
    print(f"  Playwright 脚本：{SCRIPT_PATH}")
    print(f"  Markdown 报告：{md_path}")
    print(f"  HTML 报告：{html_path}")
    print(f"  失败截图目录：{SCREENSHOT_DIR}")
    print("=" * 50)


if __name__ == "__main__":
    main()
