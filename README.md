# AI 测试 Agent

> 一个从 PRD 文档自动生成测试用例的 AI Agent。目标是把测试工程师从重复的用例编写中解放出来。
> 这是一个循序渐进的实战项目：从「文档 → 用例」开始，逐步扩展到接口自动化、UI 自动化和测试报告。

## 当前进度

| 阶段 | 状态 |
|---|---|
| ① PRD 文档 → 测试用例 | ✅ 已完成 |
| ② 用例 → 接口自动化脚本 | 🚧 规划中 |
| ③ 执行引擎 + 测试报告 | 🚧 规划中 |
| ④ UI 自动化 | 🚧 规划中 |

## 这一版做了什么

读一份 PRD 文档，自动提炼测试点，生成结构化的测试用例表（CSV + Markdown）。覆盖正常、边界、异常三类场景，人工核对后再进入后续自动化环节。

**工程上的几个考虑**（区别于玩具 Demo 的地方）：

- **结构化输出**：大模型强制按 JSON 返回，用 Pydantic 校验字段，格式错误自动重试——不让脏数据流进用例表。
- **长文档切块**：按章节切分 PRD，逐块处理，避免超出模型上下文、丢失细节。
- **提示词外置**：所有提示词在 `prompts/` 独立文件里，调优 AI 行为无需改代码。
- **零成本自测**：内置 mock 模式，不配置任何 API Key 也能跑通全流程。
- **人工卡点**：只产出用例表供核对，不擅自往下自动执行。
- **安全**：`.env`（含真实 API Key）通过 `.gitignore` 排除，仓库里只有占位模板。

## 快速开始

### 1. 安装依赖
```bash
python3 -m pip install -r requirements.txt
```

### 2. 零成本体验（推荐）
无需任何 API Key，用内置假数据跑通全流程：
```bash
python3 main.py sample/prd_sample.md
```
产物在 `output/` 目录（CSV 可用 Excel 打开，Markdown 便于阅读）。

### 3. 接入真实大模型（DeepSeek）

1. 注册：打开 platform.deepseek.com，手机号注册并充值 10~20 元（很耐用）。
2. 创建 API Key：控制台 → API Keys → 创建，复制 `sk-` 开头的密钥（**只显示一次，立即保存**）。
3. 把 `.env.example` 复制为 `.env`，填入：
   ```
   DEEPSEEK_API_KEY=sk-你刚才复制的密钥
   USE_MOCK=false
   ```
4. 用你自己的 PRD 运行：
   ```bash
   python3 main.py /path/to/需求文档.md
   ```
   支持 `.md` / `.txt` / `.docx`（Word）。

> ⚠️ `.env` 已在 `.gitignore` 中，永远不要把它或真实 API Key 提交到仓库。

## 项目结构
```
test-agent/
├── main.py          入口：串联整个流程
├── config.py        配置：读取 .env 参数
├── parser.py        解析：读取文档 + 按章节切块
├── generator.py     生成：调用大模型 + 校验 + 重试 + mock
├── models.py        数据结构：用例字段定义与校验
├── prompts/         提示词：调优 AI 行为改这里
│   └── testcase_prompt.txt
├── sample/          示例 PRD
├── .env.example     配置模板（仅占位符，可安全提交）
└── requirements.txt 依赖清单
```

## 调优用例质量

生成结果不理想时，优先改 `prompts/testcase_prompt.txt`：
- 用例太笼统 → 强调「步骤要具体到按钮和字段」。
- 边界场景不够 → 加「每个输入字段都要考虑空值、超长、特殊字符」。
- 想加字段 → 同步修改 `models.py` 和提示词里的 JSON 结构。

## 技术栈

Python · OpenAI SDK（兼容 DeepSeek）· Pydantic · python-docx

---

*这个项目记录了一名测试工程师向 AI Agent 测试转型的学习路径。后续阶段持续更新中。*
