# AI 测试 Agent

> 一个从需求文档自动生成测试用例、并进一步生成接口自动化脚本并执行的 AI Agent。
> 目标是把测试工程师从重复的用例编写和执行中解放出来。
> 这是一个循序渐进的实战项目，每完成一步都能真实运行、看到结果。

## 当前进度

| 阶段 | 状态 |
|---|---|
| ① PRD 文档 → 测试用例 | ✅ 已完成 |
| ② 接口文档 → 接口自动化脚本 → 执行 → 报告 | ✅ 已完成 |
| ③ UI 自动化 | 🚧 规划中 |

## 能力一：PRD 文档 → 测试用例

读一份 PRD 文档，自动提炼测试点，生成结构化的测试用例表（CSV + Markdown）。覆盖正常、边界、异常三类场景。

```bash
python3 main.py sample/prd_sample.md
```

## 能力二：接口自动化测试（完整闭环）

一端是标准 OpenAPI 接口文档，另一端是一个**真实可运行的靶场服务**。Agent 自动解析接口 → AI 生成接口用例 → 转成 pytest 脚本 → 启动靶场执行 → 产出测试报告。

```bash
python3 api_main.py
```

一条命令跑完全流程，你会看到类似结果：

```
[1/5] 解析 OpenAPI 接口文档...      解析出 5 个接口
[2/5] 生成接口测试用例...           共 15 条用例
[3/5] 生成 pytest 脚本...
[4/5] 启动靶场并执行测试...         通过 14 / 失败 1 / 通过率 93.3%
[5/5] 生成测试报告...
```

**那 1 条失败是特意设计的**：靶场里故意埋了一个「前导零手机号被错误拒绝」的缺陷，测试精准地发现了它——这正是自动化测试的价值证明。

**工程上的关键设计**（区别于玩具 Demo 的地方）：

- **接口脚本用模板生成**：AI 只负责设计用例数据，脚本结构由稳定模板拼装——可预测、好调试。
- **零额外依赖的靶场**：用标准库 `http.server` 实现 REST 服务，不装 Flask/FastAPI 也能真实跑起来。
- **真实执行**：pytest 真跑、HTTP 请求真发、断言真实生效，不是模拟结果。
- **双格式报告**：Markdown + HTML（含通过率、用例明细、失败堆栈）。
- **结构化输出 + 重试**：大模型强制 JSON 返回并校验，格式错误自动重试。
- **提示词外置**：调优 AI 行为只改 `prompts/` 下文件，不用动代码。
- **零成本自测**：内置 mock 模式，不配 API Key 也能跑通全流程。
- **安全**：`.env`（含真实 API Key）通过 `.gitignore` 排除，仓库里只有占位模板。

## 快速开始

### 1. 安装依赖
```bash
python3 -m pip install -r requirements.txt
```

### 2. 零成本体验（推荐先做）
无需任何 API Key，用内置假数据跑通两个流程：
```bash
python3 main.py sample/prd_sample.md      # 能力一：PRD → 用例
python3 api_main.py                        # 能力二：接口自动化闭环
```
产物在 `output/` 目录（用例表、pytest 脚本、测试报告）。

### 3. 接入真实大模型（DeepSeek）

1. 注册：打开 platform.deepseek.com，手机号注册并充值 10~20 元（很耐用）。
2. 创建 API Key：控制台 → API Keys → 创建，复制 `sk-` 开头的密钥（**只显示一次，立即保存**）。
3. 把 `.env.example` 复制为 `.env`，填入：
   ```
   DEEPSEEK_API_KEY=sk-你刚才复制的密钥
   USE_MOCK=false
   ```
4. 重新运行上面的命令，接口用例设计就会由真实 AI 完成。

> ⚠️ `.env` 已在 `.gitignore` 中，永远不要把它或真实 API Key 提交到仓库。

## 项目结构
```
test-agent/
├── main.py              入口一：PRD → 测试用例
├── api_main.py          入口二：接口自动化闭环
├── config.py            配置：读取 .env 参数
├── parser.py            解析：PRD 文档 + 切块
├── generator.py         生成：PRD → 用例（大模型 + 校验 + mock）
├── api_parser.py        解析：OpenAPI → 接口清单
├── api_test_generator.py 生成：接口用例 + pytest 脚本
├── mock_server.py       靶场：可运行的 REST 服务（含故意埋入的缺陷）
├── runner.py            执行：启动靶场 + 跑 pytest
├── pytest_collect.py    pytest 插件：收集每条用例结果
├── report.py           报告：Markdown + HTML
├── models.py           数据结构：用例字段定义与校验
├── prompts/             提示词：调优 AI 行为改这里
│   ├── testcase_prompt.txt
│   └── api_prompt.txt
├── sample/              示例文档（PRD + OpenAPI）
│   ├── prd_sample.md
│   ├── api_prd.md
│   └── openapi.json
├── .env.example         配置模板（仅占位符，可安全提交）
└── requirements.txt     依赖清单
```

## 调优用例质量

生成结果不理想时，优先改 `prompts/` 下的提示词：
- 用例太笼统 → 强调「步骤要具体到按钮和字段」。
- 边界场景不够 → 加「每个输入字段都要考虑空值、超长、特殊字符」。
- 想加字段 → 同步修改 `models.py` 和提示词里的 JSON 结构。

## 技术栈

Python · OpenAI SDK（兼容 DeepSeek）· Pydantic · python-docx · pytest · requests

*这个项目记录了一名测试工程师向 AI Agent 测试转型的学习路径。*
