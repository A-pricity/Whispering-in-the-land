# 大纲分析 WebSocket 状态更新修复

## 问题描述

上传大纲文件后，前端页面一直显示 "processing" 状态，即使后端已经成功完成分析并发送了 WebSocket 消息。

## 问题原因

**前端监听的消息类型不匹配：**

- 前端监听：`task_update`
- 后端发送：`syllabus_analysis_progress`、`syllabus_analysis_completed`、`syllabus_analysis_failed`

导致前端无法接收到后端的状态更新消息。

## 修复内容

### 1. 修复大纲列表页面 (`SyllabusList.vue`)

**修复前：**
```javascript
wsClient.on('task_update', handleTaskUpdate)
```

**修复后：**
```javascript
// 监听大纲分析相关的消息
wsClient.on('syllabus_analysis_progress', handleSyllabusProgress)
wsClient.on('syllabus_analysis_completed', handleSyllabusCompleted)
wsClient.on('syllabus_analysis_failed', handleSyllabusFailed)
```

**新增的处理函数：**

```javascript
function handleSyllabusProgress(data) {
  const { syllabus_id, progress, message } = data
  // 更新进度状态
}

function handleSyllabusCompleted(data) {
  const { syllabus_id, result } = data
  ElMessage.success(`大纲分析完成！提取到 ${result?.total_extracted || 0} 首诗词`)
  fetchSyllabi() // 刷新列表
}

function handleSyllabusFailed(data) {
  const { syllabus_id, error } = data
  ElMessage.error(`大纲分析失败: ${error || '未知错误'}`)
  fetchSyllabi() // 刷新列表
}
```

### 2. 修复大纲详情页面 (`SyllabusDetail.vue`)

同样的修复，监听正确的消息类型并处理状态更新。

## 后端消息格式

### 进度消息 (`syllabus_analysis_progress`)
```json
{
  "type": "syllabus_analysis_progress",
  "syllabus_id": "uuid",
  "progress": 50,
  "message": "正在分析..."
}
```

### 完成消息 (`syllabus_analysis_completed`)
```json
{
  "type": "syllabus_analysis_completed",
  "syllabus_id": "uuid",
  "result": {
    "syllabus_id": "uuid",
    "total_extracted": 12,
    "saved_count": 12,
    "skipped_count": 0
  }
}
```

### 失败消息 (`syllabus_analysis_failed`)
```json
{
  "type": "syllabus_analysis_failed",
  "syllabus_id": "uuid",
  "error": "错误信息"
}
```

## 测试验证

### 测试步骤

1. 上传一个正确的古诗词教学大纲
2. 观察页面状态变化：
   - ✅ 上传成功后显示 "分析中"
   - ✅ 分析过程中状态保持 "分析中"
   - ✅ 分析完成后自动更新为 "已完成"
   - ✅ 显示成功消息："大纲分析完成！提取到 X 首诗词"
   - ✅ 诗词数量自动更新

3. 上传一个错误的文档（如算法课程大纲）
4. 观察错误处理：
   - ✅ 显示 "分析中"
   - ✅ 分析失败后更新为 "失败"
   - ✅ 显示错误消息

### 预期结果

**成功案例：**
```
1. 上传文件 → "上传成功，正在分析中..."
2. WebSocket 进度消息 → 状态保持 "分析中"
3. WebSocket 完成消息 → 状态变为 "已完成"
4. 成功提示 → "大纲分析完成！提取到 12 首诗词"
5. 列表刷新 → 显示诗词数量 "12"
```

**失败案例：**
```
1. 上传文件 → "上传成功，正在分析中..."
2. WebSocket 失败消息 → 状态变为 "失败"
3. 错误提示 → "大纲分析失败: [具体错误信息]"
4. 列表刷新 → 显示失败状态
```

## 相关文件

### 修改的文件
- `frontend/src/views/syllabus/SyllabusList.vue`
- `frontend/src/views/syllabus/SyllabusDetail.vue`

### 后端相关文件（无需修改）
- `backend/syllabus_tasks.py` - 发送 WebSocket 消息

## 注意事项

1. **WebSocket 连接**：确保 WebSocket 已正确连接
2. **消息类型**：前端监听的消息类型必须与后端发送的一致
3. **ID 匹配**：使用 `syllabus_id` 而不是 `task_id` 来匹配消息
4. **状态刷新**：完成或失败后都要刷新列表以获取最新状态

## 其他待修复问题

### 成就系统错误

**错误信息：**
```
AttributeError: Neither 'BinaryExpression' object nor 'Comparator' object has an attribute 'astext'
```

**状态：** 已修复代码，需要重启 Celery Worker

**解决方法：**
```bash
restart_celery.bat
```

修复后的代码已经将 `.astext` 改为使用 `cast()`，但 Celery Worker 还在运行旧代码。

## 总结

这次修复解决了大纲分析功能中前端状态不更新的问题。主要原因是 WebSocket 消息类型不匹配。修复后，前端能够正确接收并处理后端的状态更新消息，用户体验得到显著改善。
