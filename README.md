# 测试 Agent · 第一步：PRD → 测试用例

这个小程序能读一份 PRD 文档，自动提炼测试点，生成结构化的测试用例表。
第一步先不生成自动化脚本，只把「读懂文档→产出用例」跑通，产出结果需要你人工核对。

## 一、准备环境

### 1. 安装依赖
在项目目录执行：
```bash
python3 -m pip install -r requirements.txt
```

### 2. 零成本自测（推荐先做这一步）
不需要任何 API Key，直接用假数据跑通整个流程，确认代码没问题：
```bash
python3 main.py sample/prd_sample.md
```
跑完去 `output/` 目录看生成的 CSV / Markdown 用例表。

### 3. 配置真实大模型（DeepSeek）
当你确认流程跑通、想生成真正基于你 PRD 的用例时：

1. 注册 DeepSeek：打开 platform.deepseek.com，手机号注册。
2. 充值：账户充值 10~20 元即可用很久。
3. 创建 API Key：控制台 → API Keys → 创建，复制那串 `sk-` 开头的密钥（**只显示一次，立刻保存**）。
4. 配置项目：把 `.env.example` 复制一份改名为 `.env`，编辑它：
   ```
   DEEPSEEK_API_KEY=sk-你刚才复制的密钥
   USE_MOCK=false
   ```
5. 用你自己的 PRD 运行：
   ```bash
   python3 main.py /path/to/你的需求文档.md
   ```
   支持 `.md`、`.txt`、`.docx`（Word）格式。

## 二、目录说明
```
test-agent/
├── main.py          入口：串联整个流程
├── config.py        配置：读取 .env 参数
├── parser.py        解析：读取文档 + 切块
├── generator.py     生成：调用大模型 + 校验 + 重试 + mock 假数据
├── models.py        数据结构：用例字段定义与校验
├── prompts/         提示词：调优 AI 行为改这里，不用动代码
│   └── testcase_prompt.txt
├── sample/          示例 PRD
├── output/          生成的用例表（人工核对在这里看）
├── .env.example     配置模板
└── requirements.txt 依赖清单
```

## 三、怎么调优用例质量
生成结果不理想时，优先改 `prompts/testcase_prompt.txt`：
- 用例太笼统 → 在提示词里强调「步骤要具体到按钮和字段」。
- 边界场景不够 → 加一句「每个输入字段都要考虑空值、超长、特殊字符」。
- 想加更多字段 → 同时改 `models.py` 和提示词里的 JSON 结构。

## 四、这一步的验收标准
- [ ] mock 模式能跑通，产出用例表
- [ ] 配好 Key 后，喂一份真实 PRD 能产出用例表
- [ ] 用例字段完整（标题/步骤/预期/优先级/类型），内容你能看懂、能修改

验收通过后，我们再进入第二步：用例 → 接口自动化脚本。
