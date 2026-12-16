"""接口自动化测试入口：OpenAPI 文档 → 用例 → pytest 脚本 → 执行 → 报告。

一键运行：
    python api_main.py

流程：
    解析接口文档 → AI 生成接口用例 → 转成 pytest 脚本 → 启动靶场执行 → 产出报告
"""
import json
import os

import api_parser
import api_test_generator as gen
import config
import report
import runner

BASE = os.path.dirname(__file__)
SPEC_PATH = os.path.join(BASE, "sample", "openapi.json")
OUTPUT_DIR = os.path.join(BASE, "output")
SCRIPT_PATH = os.path.join(OUTPUT_DIR, "generated_api_tests.py")
RESULT_JSON = os.path.join(OUTPUT_DIR, "_result.json")


def main():
    print("=" * 50)
    print("接口自动化测试 Agent")
    mode = "MOCK 假数据（零成本）" if config.USE_MOCK else f"真实模型 {config.DEEPSEEK_MODEL}"
    print(f"模式：{mode}")
    print("=" * 50)

    # 1. 解析接口文档
    print("\n[1/5] 解析 OpenAPI 接口文档...")
    spec = api_parser.load_spec(SPEC_PATH)
    endpoints = api_parser.extract_endpoints(spec)
    print(f"      解析出 {len(endpoints)} 个接口")

    # 2. 生成接口用例
    print("\n[2/5] 生成接口测试用例...")
    cases_by_endpoint = {}
    total_cases = 0
    for ep in endpoints:
        cases = gen.generate_cases(ep)
        cases_by_endpoint[ep["operationId"]] = cases
        total_cases += len(cases)
        print(f"      {ep['operationId']}: {len(cases)} 条")
    print(f"      共 {total_cases} 条用例")

    # 3. 转成 pytest 脚本
    print("\n[3/5] 生成 pytest 脚本...")
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    base_url = spec.get("servers", [{}])[0].get("url", "http://127.0.0.1:8765")
    # 靶场固定在 runner.PORT 端口运行，替换文档里的地址
    base_url = f"http://127.0.0.1:{runner.PORT}"
    script = gen.cases_to_pytest(cases_by_endpoint, base_url)
    with open(SCRIPT_PATH, "w", encoding="utf-8") as f:
        f.write(script)
    print(f"      脚本：{SCRIPT_PATH}")

    # 4. 执行
    print("\n[4/5] 启动靶场并执行测试...")
    result = runner.run(SCRIPT_PATH, RESULT_JSON)
    print(f"      执行 {result['total']} 条：通过 {result['passed']} / 失败 {result['failed']}"
          f" / 通过率 {result['pass_rate']}%")

    # 5. 报告
    print("\n[5/5] 生成测试报告...")
    md_path, html_path = report.generate(result, OUTPUT_DIR)

    print("\n" + "=" * 50)
    print("完成！")
    print(f"  pytest 脚本：{SCRIPT_PATH}")
    print(f"  Markdown 报告：{md_path}")
    print(f"  HTML 报告：{html_path}")
    print("=" * 50)


if __name__ == "__main__":
    main()
