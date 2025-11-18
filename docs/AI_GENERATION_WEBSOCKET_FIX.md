# AI 生成功能 WebSocket 消息监听修复总结

## 问题描述

所有 AI 生成功能（教学材料、练习题、课程设计）都存在同样的问题：
- **后端任务成功完成**
- **前端页面不更新**，还是显示"生成中..."或初始状态

## 根本原因

前端只监听了 `task_update` 类型的 WebSocket 消息，但后端实际发送的是以下类型的消息：
- `task_started` - 任务开始
- `task_progress` - 任务进度更新
- `task_completed` - 任务完成
- `task_failed` - 任务失败

由于消息类型不匹配，前端无法接收到任务完成的通知。

## 修复方案

### 统一修复模式

对所有 AI 生成页面应用相同的修复：

#### 1. 修改 WebSocket 连接函数

**修改前：**
```javascript
function connectWebSocket() {
  if (!wsClient.isConnected.value) {
    wsClient.connect(authStore.user.id, authStore.token)
  }
  
  wsClient.off('task_update', handleTaskUpdate)
  wsClient.on('task_update', handleTaskUpdate)
}
```

**修改后：**
```javascript
function connectWebSocket() {
  if (!wsClient.isConnected.value) {
    wsClient.connect(authStore.user.id, authStore.token)
  }
  
  // 移除旧的监听器
  wsClient.off('task_progress', handleTaskUpdate)
  wsClient.off('task_completed', handleTaskUpdate)
  wsClient.off('task_failed', handleTaskUpdate)
  wsClient.off('task_started', handleTaskUpdate)
  wsClient.off('task_update', handleTaskUpdate)
  
  // 添加新的监听器 - 监听所有类型的任务更新消息
  wsClient.on('task_progress', handleTaskUpdate)
  wsClient.on('task_completed', handleTaskUpdate)
  wsClient.on('task_failed', handleTaskUpdate)
  wsClient.on('task_started', handleTaskUpdate)
  wsClient.on('task_update', handleTaskUpdate)
}
```

#### 2. 修改任务更新处理函数

**修改前：**
```javascript
function handleTaskUpdate(data) {
  if (data.task_id !== taskId.value) return
  
  taskStatus.value = data.status
  
  if (data.status === 'completed') {
    // 处理完成
  } else if (data.status === 'failed') {
    // 处理失败
  }
}
```

**修改后：**
```javascript
function handleTaskUpdate(data) {
  console.log('收到任务更新:', data)
  
  if (data.task_id !== taskId.value) {
    console.log('任务ID不匹配，忽略此消息')
    return
  }
  
  console.log('处理当前任务的更新')
  
  taskStatus.value = data.status
  
  if (data.progress !== undefined) {
    progress.value = data.progress
    console.log('更新进度:', progress.value)
  }
  
  // 兼容多种状态值格式
  if (data.status === 'completed' || data.status === TASK_STATUS.COMPLETED) {
    console.log('任务完成')
    // 处理完成逻辑
  } else if (data.status === 'failed' || data.status === TASK_STATUS.FAILED) {
    console.log('任务失败:', data.error || data.message)
    // 处理失败逻辑
  } else if (data.status === 'processing' || data.status === 'progress' || data.status === TASK_STATUS.PROGRESS) {
    console.log('任务处理中:', data.message)
    // 处理进度更新
  }
}
```

#### 3. 修改组件卸载清理

**修改前：**
```javascript
onUnmounted(() => {
  wsClient.off('task_update', handleTaskUpdate)
})
```

**修改后：**
```javascript
onUnmounted(() => {
  // 移除所有任务更新监听器
  wsClient.off('task_progress', handleTaskUpdate)
  wsClient.off('task_completed', handleTaskUpdate)
  wsClient.off('task_failed', handleTaskUpdate)
  wsClient.off('task_started', handleTaskUpdate)
  wsClient.off('task_update', handleTaskUpdate)
})
```

## 已修复的文件

### 1. 教学材料生成
- ✅ `frontend/src/views/ai/TeachingMaterialGenerate.vue`
- 修复了 WebSocket 监听
- 修复了 onUnmounted 清理
- 添加了详细日志

### 2. 练习题生成
- ✅ `frontend/src/views/ai/ExerciseGenerate.vue`
- 修复了 WebSocket 监听
- 修复了 onUnmounted 清理
- 添加了详细日志
- 优化了 AI Prompt（修复题目格式问题）

### 3. 课程设计生成
- ✅ `frontend/src/views/ai/CourseDesignGenerate.vue`
- 修复了 WebSocket 监听
- 修复了 onUnmounted 清理
- 添加了详细日志

## 测试步骤

### 通用测试流程

对每个 AI 生成功能执行以下测试：

1. **打开浏览器开发者工具**（F12）
2. **进入生成页面**
3. **填写表单并点击生成**
4. **观察 Console 日志**，应该看到：
   ```
   连接WebSocket...
   用户ID: xxx
   Token: 已设置
   WebSocket连接状态: true
   WebSocket监听器已设置
   收到任务更新: {...}
   处理当前任务的更新
   更新进度: 10
   更新进度: 30
   ...
   任务完成
   ```

5. **验证页面行为**：
   - 进度条正常更新
   - 任务完成后显示成功消息
   - 页面自动跳转或显示结果

### 教学材料生成测试

1. 选择诗词
2. 选择材料类型
3. 点击"开始生成"
4. 等待生成完成
5. 验证：
   - ✅ 进度条更新到 100%
   - ✅ 显示"教学材料生成成功！"
   - ✅ 自动获取并显示生成结果
   - ✅ 结果列表展开显示内容

### 练习题生成测试

1. 选择诗词
2. 选择题型和数量
3. 点击"开始生成"
4. 等待生成完成
5. 验证：
   - ✅ 进度条更新到 100%
   - ✅ 显示"练习题生成成功！共生成 X 道题目"
   - ✅ 2秒后自动跳转到练习题列表
   - ✅ 列表中显示新生成的题目
   - ✅ 题目格式正确（题目和选项分离）

### 课程设计生成测试

1. 填写课程设计表单
2. 点击"开始生成"
3. 等待生成完成
4. 验证：
   - ✅ 进度条更新到 100%
   - ✅ 显示"课程设计生成成功！"
   - ✅ 显示"查看课程设计"按钮
   - ✅ 历史记录列表更新

## 调试技巧

### 1. 检查 WebSocket 连接

在 Console 中输入：
```javascript
wsClient.isConnected.value
```

应该返回 `true`。

### 2. 检查监听器

在 Console 中输入：
```javascript
wsClient.listeners
```

应该看到注册的监听器列表。

### 3. 手动触发测试

在 Console 中输入：
```javascript
wsClient.handleMessage({
  type: 'task_completed',
  task_id: 'your-task-id',
  status: 'completed',
  progress: 100
})
```

### 4. 查看 WebSocket 消息

在 Network 标签页中：
1. 筛选 WS（WebSocket）
2. 点击 WebSocket 连接
3. 查看 Messages 标签
4. 观察收发的消息

## 常见问题

### Q1: 页面还是不更新？

**检查清单：**
- [ ] 浏览器已刷新（Ctrl+F5）
- [ ] 后端服务正常运行
- [ ] Redis 服务正常运行
- [ ] WebSocket 连接成功（检查 Console）
- [ ] 收到 WebSocket 消息（检查 Network -> WS）
- [ ] 任务 ID 匹配（检查 Console 日志）

### Q2: WebSocket 连接失败？

**可能原因：**
1. Token 过期 - 重新登录
2. 后端服务未启动 - 启动后端
3. Redis 未启动 - 启动 Redis
4. 网络问题 - 检查网络连接

### Q3: 收到消息但页面不更新？

**检查：**
1. 任务 ID 是否匹配
2. 状态值是否正确
3. 是否有 JavaScript 错误
4. 监听器是否正确注册

### Q4: 进度条不更新？

**检查：**
1. 是否收到 `task_progress` 消息
2. `data.progress` 字段是否存在
3. `progress.value` 是否正确赋值

## 技术细节

### WebSocket 消息格式

后端发送的消息格式：

```javascript
{
  type: 'task_completed',  // 消息类型
  task_id: 'xxx',          // 任务ID
  ai_task_id: 'xxx',       // AI任务ID
  status: 'completed',     // 任务状态
  progress: 100,           // 进度（0-100）
  message: '...',          // 消息文本
  result: {                // 结果数据（仅完成时）
    // 具体结果字段
  },
  error: '...'             // 错误信息（仅失败时）
}
```

### 状态值对照

| 后端状态 | 前端常量 | 说明 |
|---------|---------|------|
| `pending` | `TASK_STATUS.PENDING` | 待处理 |
| `processing` / `progress` | `TASK_STATUS.PROGRESS` | 处理中 |
| `completed` | `TASK_STATUS.COMPLETED` | 已完成 |
| `failed` | `TASK_STATUS.FAILED` | 失败 |

### 消息类型对照

| 消息类型 | 触发时机 | 包含字段 |
|---------|---------|---------|
| `task_started` | 任务开始 | `task_id`, `status`, `task_type` |
| `task_progress` | 进度更新 | `task_id`, `progress`, `message` |
| `task_completed` | 任务完成 | `task_id`, `status`, `result` |
| `task_failed` | 任务失败 | `task_id`, `status`, `error` |

## 相关文档

- [WebSocket 客户端实现](../frontend/src/utils/websocket.js)
- [任务发布器实现](../backend/task_publisher.py)
- [Redis 订阅器实现](../backend/redis_subscriber.py)
- [练习题格式修复](./EXERCISE_GENERATION_FIX.md)
- [CORS 修复](./CORS_FIX_SUMMARY.md)

## 总结

通过统一修复所有 AI 生成页面的 WebSocket 监听逻辑：

1. ✅ 监听所有类型的任务更新消息
2. ✅ 兼容多种状态值格式
3. ✅ 添加详细的调试日志
4. ✅ 正确清理监听器
5. ✅ 提供完整的测试和调试指南

现在所有 AI 生成功能都能正确接收任务完成通知并更新页面了！
