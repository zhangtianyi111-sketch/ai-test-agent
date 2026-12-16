# 推送到 GitHub 操作指南

本地仓库已经准备好了：代码、README、`.gitignore` 都已提交，且确认没有任何 API Key 进入仓库。
现在只差把它推到 GitHub。全程约 3 分钟，照下面做。

---

## 第一步：在 GitHub 创建远程仓库

1. 打开 https://github.com/new 并登录（没有账号先注册一个）。
2. 填写：
   - **Repository name**：`ai-test-agent`（或你喜欢的名字）
   - **Description**（可填）：`An AI agent that generates test cases from PRD docs`
   - 选 **Public**（我们之前定的公开仓库）
   - **不要**勾选 "Add a README file"、".gitignore"、"license"——本地已有，勾了会冲突。
3. 点 **Create repository**。

创建后会看到一段 "…or push an existing repository from the command line" 的提示，先别关页面。

---

## 第二步：本地推送

打开终端，执行（把 `你的用户名` 换成你 GitHub 的用户名）：

```bash
cd /Users/bytedance/WorkBuddy/2026-12-16-17-43-32/test-agent

git remote add origin https://github.com/你的用户名/ai-test-agent.git
git branch -M main
git push -u origin main
```

执行 `git push` 时会弹出 GitHub 登录授权：
- 浏览器会自动打开授权页面，点 **Authorize** 即可；
- 如果让你输密码，GitHub 现在不支持账号密码，需要用 **Personal Access Token**（见下方备选）。

---

## 备选：如果需要 Personal Access Token

1. GitHub 右上角头像 → Settings → Developer settings → Personal access tokens → Tokens (classic)。
2. Generate new token (classic)，勾选 `repo` 权限，生成后**立即复制保存**（只显示一次）。
3. `git push` 提示输入密码时，粘贴这个 token（不是你的 GitHub 密码）。

---

## 第三步：验证

刷新你刚创建的仓库页面，应该能看到：
- ✅ README.md 渲染出来（项目介绍、进度表）
- ✅ 代码文件 `main.py`、`parser.py` 等
- ✅ 没有 `.env`、没有 `output/` 目录、没有真实 API Key

如果看到内容，就大功告成了。

---

## 以后怎么维护（日常命令）

每完成一步开发，用这三连提交：

```bash
git add .
git commit -m "feat: 简单描述这次改了什么"
git push
```

记住：**永远不要把 `.env` 加进去**。`.gitignore` 已经帮你挡住了，但提交前扫一眼总没错。
