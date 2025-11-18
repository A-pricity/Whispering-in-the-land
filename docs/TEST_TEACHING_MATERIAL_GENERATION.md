# 教学材料生成功能测试指南

## 问题描述

教学材料生成后端成功完成，但前端页面一直显示"生成中"，进度条停在 0%，没有显示结果。

## 修复内容

### 1. 添加 WebSocket 监听器初始化

**问题：**
- `onMounted` 钩子中只连接了 WebSocket，但没有设置监听器
- 监听器只在 `connectWebSocket()` 函数中设置，而这个函数只在提交任务时调用
- 如果页面刷新或重新进入，监听器可能没有正确设置

**修复：**
在 `onMounted` 钩子中同时设置监听器，确保页面加载时就能接收消息。

### 2. 改进 connectWebSocket 函数

**添加内容：**
- 移除旧监听器（避免重复）
- 添加详细的调试日志
- 确保 WebSocket 连接状态正确

### 3. 增强调试日志

**添加的日志：**
```javascript
console.log('收到任务更新:', data)
console.log('当前任务ID:', taskId.value)
console.log('消息任务ID:', data.task_id)
console.log('消息AI任务ID:', data.ai_task_id)
console.log('消息类型:', data.type)
console.log('消息状态:', data.status)
```

---

## 测试步骤

### 准备工作

1. **确保服务正在运行**
   - 后端 API 服务
   - Celery Worker
   - Redis
   - WebSocket 服务

2. **清除浏览器缓存**
   - 按 Ctrl+Shift+Delete
   - 或者硬刷新：Ctrl+F5

### 测试流程

#### 步骤 1：打开页面

1. 登录系统
2. 进入"AI生成" → "生成教学材料"
3. 打开浏览器开发者工具（F12）
4. 切换到 Console 标签

**预期日志：**
```
页面加载，初始化 WebSocket
WebSocket 监听器已在 onMounted 中设置
```

#### 步骤 2：选择诗词和材料类型

1. 在"选择诗词"下拉框中选择一首诗词（如"静夜思"）
2. 勾选至少一种材料类型（如"教学设计"）
3. （可选）填写自定义要求

#### 步骤 3：提交生成任务

1. 点击"开始生成"按钮
2. 观察页面变化
3. 观察控制台日志

**预期页面变化：**
- ✅ 按钮变为"生成中..."并禁用
- ✅ 显示"生成进度"卡片
- ✅ 进度条开始显示（可能从 0% 开始）
- ✅ 显示状态标签（如"待处理"或"进行中"）

**预期控制台日志：**
```
连接WebSocket...
用户ID: xxx-xxx-xxx
Token: 已设置
WebSocket连接状态: true
WebSocket监听器已设置
```

#### 步骤 4：等待任务完成

**观察进度更新：**

每次收到 WebSocket 消息时，控制台应该显示：
```
收到任务更新: {type: "task_progress", ...}
当前任务ID: xxx-xxx-xxx
消息任务ID: xxx-xxx-xxx
消息AI任务ID: xxx-xxx-xxx
消息类型: task_progress
消息状态: processing
处理当前任务的更新
更新进度: 30
```

**预期页面变化：**
- ✅ 进度条逐渐增加（10% → 30% → 50% → 70% → 90% → 100%）
- ✅ 状态标签更新为"进行中"
- ✅ 显示当前进度消息

#### 步骤 5：任务完成

**预期控制台日志：**
```
收到任务更新: {type: "task_completed", ...}
当前任务ID: xxx-xxx-xxx
消息任务ID: xxx-xxx-xxx
消息AI任务ID: xxx-xxx-xxx
消息类型: task_completed
消息状态: completed
处理当前任务的更新
Task completed, result: {...}
```

**预期页面变化：**
- ✅ 进度条达到 100%
- ✅ 状态标签变为"已完成"（绿色）
- ✅ 显示成功消息："教学材料生成成功！"
- ✅ 1秒后自动显示"生成结果"卡片
- ✅ 结果卡片中显示生成的教学材料

#### 步骤 6：查看结果

**预期显示：**
- ✅ 折叠面板显示生成的材料
- ✅ 材料标题正确（如"教学设计"）
- ✅ 材料内容以 Markdown 格式渲染
- ✅ 显示操作按钮：复制、导出、编辑、优化

---

## 常见问题排查

### 问题 1：进度条一直是 0%

**可能原因：**
- WebSocket 未连接
- 监听器未设置
- 任务ID不匹配

**排查步骤：**
1. 检查控制台是否有"WebSocket监听器已设置"日志
2. 检查是否收到任务更新消息
3. 如果收到消息但显示"任务ID不匹配"，检查任务ID是否一致

**解决方法：**
- 刷新页面重试
- 检查 WebSocket 连接状态
- 查看后端 Celery Worker 日志

### 问题 2：收不到 WebSocket 消息

**可能原因：**
- WebSocket 连接断开
- 后端未发送消息
- 消息被过滤

**排查步骤：**
1. 检查控制台 Network 标签，查看 WebSocket 连接状态
2. 检查后端 Celery Worker 日志，确认任务是否成功
3. 检查 Redis 是否正常运行

**解决方法：**
- 重启 Celery Worker
- 检查 Redis 连接
- 查看后端日志

### 问题 3：任务ID不匹配

**症状：**
控制台显示：
```
任务ID不匹配，忽略此消息. Expected: xxx, Received: yyy
```

**可能原因：**
- 前端存储的任务ID与后端发送的不一致
- 多个任务同时运行

**解决方法：**
- 检查后端返回的任务ID字段名（task_id 或 ai_task_id）
- 确保前端正确存储了任务ID
- 避免同时提交多个任务

### 问题 4：任务完成但没有显示结果

**可能原因：**
- `fetchResults()` 函数失败
- API 返回数据格式不正确
- 数据库中没有保存材料

**排查步骤：**
1. 检查控制台是否有 API 错误
2. 检查 Network 标签，查看 `/teaching-materials` 请求
3. 检查数据库中是否有新记录

**解决方法：**
- 检查后端 API 日志
- 验证数据库连接
- 手动调用 API 测试

---

## 调试技巧

### 1. 查看 WebSocket 连接

在浏览器开发者工具的 Network 标签中：
1. 筛选 WS（WebSocket）
2. 查看连接状态
3. 查看消息收发记录

### 2. 查看后端日志

Celery Worker 窗口应该显示：
```
Task teaching_material_tasks.generate_teaching_material[xxx] received
AI generation completed
Task succeeded in X.XXs
```

### 3. 手动测试 API

使用 Postman 或 curl 测试：
```bash
# 获取教学材料列表
curl -H "Authorization: Bearer YOUR_TOKEN" \
  http://localhost:8000/api/v1/teaching-materials?poetry_id=POETRY_ID
```

### 4. 检查 Redis

```bash
# 连接 Redis
redis-cli

# 查看所有键
KEYS *

# 查看任务更新频道
PUBSUB CHANNELS task_updates:*
```

---

## 成功标准

测试通过的标准：

- ✅ 页面加载时正确初始化 WebSocket
- ✅ 提交任务后显示进度卡片
- ✅ 进度条实时更新（不停留在 0%）
- ✅ 任务完成后显示成功消息
- ✅ 自动显示生成结果
- ✅ 结果内容正确渲染
- ✅ 操作按钮可用

---

## 相关文件

### 前端
- `frontend/src/views/ai/TeachingMaterialGenerate.vue`
- `frontend/src/utils/websocket.js`
- `frontend/src/stores/auth.js`

### 后端
- `backend/teaching_material_tasks.py`
- `backend/task_publisher.py`
- `backend/websocket.py`

---

**最后更新**: 2025-11-16
