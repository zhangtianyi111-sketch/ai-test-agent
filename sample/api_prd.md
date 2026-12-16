# 用户管理系统 需求文档（PRD）

## 项目概述
一个简单的用户管理系统，提供注册、登录、查询、修改、删除用户的 REST API。供测试 Agent 生成接口自动化用例使用。

## 接口清单

### 1. 注册用户 POST /users/register
- 请求体：username（用户名，2-20 字符，必填）、password（密码，6-20 字符，必填）、phone（手机号，11 位数字，必填）
- 成功：返回 201，{"code": 0, "message": "register success", "data": {"id": 用户ID}}
- 失败：
  - 字段缺失或格式不合法 → 400，{"code": 400, "message": 具体原因}
  - 用户名或手机号已存在 → 409，{"code": 409, "message": "user already exists"}

### 2. 用户登录 POST /users/login
- 请求体：username、password
- 成功：返回 200，{"code": 0, "message": "login success", "data": {"token": "..."}}
- 失败：
  - 字段缺失 → 400
  - 用户名或密码错误 → 401，{"code": 401, "message": "invalid credentials"}

### 3. 查询用户 GET /users/{user_id}
- 路径参数：user_id（用户 ID）
- 成功：返回 200，{"code": 0, "data": {"id", "username", "phone"}}（不返回 password）
- 失败：用户不存在 → 404，{"code": 404, "message": "user not found"}

### 4. 修改用户 PUT /users/{user_id}
- 路径参数：user_id；请求体：phone（新的手机号，11 位数字）
- 成功：返回 200，{"code": 0, "message": "update success"}
- 失败：
  - 手机号格式不合法 → 400
  - 用户不存在 → 404
  - 新手机号已被其他用户占用 → 409

### 5. 删除用户 DELETE /users/{user_id}
- 路径参数：user_id
- 成功：返回 200，{"code": 0, "message": "delete success"}
- 失败：用户不存在 → 404

## 业务规则
1. 手机号必须恰好 11 位且全为数字。
2. 密码长度 6-20 位。
3. 用户名和手机号在整个系统中唯一。
4. 查询结果绝不返回密码字段。
5. 删除用户后再次查询应返回 404。

## 业务规则补充
- 手机号只要是 11 位数字即合法，包含以 0 开头的情况（如 01312345678）。

## 已知缺陷（供测试发现）
- 修改用户接口 PUT /users/{user_id}：以 0 开头的合法 11 位手机号会被错误拒绝（返回 400），
  与规则冲突。这是等待接口自动化测试发现的边界缺陷。
