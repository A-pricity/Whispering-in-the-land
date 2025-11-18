# AI 生成页面状态更新修复

## 问题描述

后端任务成功完成（日志显示 `succeeded`），但前端页面一直停留在"生成中"状态，没有显示结果或跳转。

**影响页面：**
1. 练习题生成 (`ExerciseGenerate.vue`)
2. 教学材料生成 (`TeachingMaterialGenerate.vue`)
3. 课程设计生成 (`CourseDesignGenerate.vue`)

## 问题原因

前端的任务ID匹配逻辑有问题：
- 后端发送的消息包含 `task_id` 和 `ai_task_id` 两个字段
- 前端只检查 `task_id`，但有时需要检查 `ai_task_id`
- 导致任务ID不匹配，消息被忽略

## 修复内容

### 1. 练习题生成页面 ✅

**文件：** `frontend/src/views/ai/ExerciseGenerate.vue`

**修复前：**
```javascript
if (data.task_id !== taskId.value) {
  console.log('任务ID不匹配，忽略此消息')
  return
}
```

**修复后：**
```javascript
// 检查任务ID匹配（支持 task_id 或 ai_task_id）
const receivedTaskId = data.task_id || data.ai_task_id
if (receivedTaskId !== taskId.value) {
  console.log('任务ID不匹配，忽略此消息. Expected:', taskId.value, 'Received:', receivedTaskId)
  return
}
```

**添加的调试日志：**
```javascript
console.log('当前任务ID:', taskId.value)
console.log('消息任务ID:', data.task_id)
console.log('消息AI任务ID:', data.ai_task_id)
```

---

### 2. 课程设计生成页面 ✅

**文件：** `frontend/src/views/ai/CourseDesignGenerate.vue`

**修复内容：** 同练习题生成页面

---

### 3. 教学材料生成页面 ✅

**文件：** `frontend/src/views/ai/TeachingMaterialGenerate.vue`

**状态：** 之前已修复，已经正确处理了 `task_id` 和 `ai_task_id`

---

## 后端消息格式

后端发送的 WebSocket 消息格式：

### 进度消息
```json
{
  "type": "task_progress",
  "task_id": "celery-task-id",
  "ai_task_id": "ai-task-uuid",
  "status": "processing",
  "progress": 50,
  "message": "正在生成..."
}
```

### 完成消息
```json
{
  "type": "task_completed",
  "task_id": "celery-task-id",
  "ai_task_id": "ai-task-uuid",
  "status": "completed",
  "progress": 100,
  "message": "生成完成！",
  "result": {
    "total_generated": 10,
    "poetry_title": "静夜思"
  }
}
```

### 失败消息
```json
{
  "type": "task_failed",
  "task_id": "celery-task-id",
  "ai_task_id": "ai-task-uuid",
  "status": "failed",
  "error": "错误信息"
}
```

---

## 任务ID说明

**两种任务ID：**

1. **task_id** - Celery 任务ID
   - 格式：UUID 字符串
   - 来源：Celery 自动生成
   - 用途：Celery 任务追踪

2. **ai_task_id** - AI 任务记录ID
   - 格式：UUID 字符串
   - 来源：数据库 `ai_tasks` 表
   - 用途：业务逻辑追踪

**前端存储的是哪个？**
- 前端 `taskId.value` 存储的是后端返回的任务ID
- 不同的API可能返回不同的ID字段
- 因此需要同时检查两个字段

---

## 测试验证

### 测试步骤

1. **清除浏览器缓存**
   - 刷新页面确保使用最新代码

2. **测试练习题生成**
   - 选择一首诗词
   - 选择题型和数量
   - 点击"开始生成"
   - 观察：
     - ✅ 进度条正常更新
     - ✅ 完成后显示成功消息
     - ✅ 自动跳转到练习题列表

3. **测试教学材料生成**
   - 选择一首诗词
   - 选择材料类型
   - 点击"开始生成"
   - 观察：
     - ✅ 进度条正常更新
     - ✅ 完成后显示成功消息
     - ✅ 自动显示生成结果

4. **测试课程设计生成**
   - 选择诗词
   - 填写课程信息
   - 点击"开始生成"
   - 观察：
     - ✅ 进度条正常更新
     - ✅ 完成后显示成功消息
     - ✅ 显示"查看课程设计"按钮

### 检查浏览器控制台

**正常日志应该包含：**
```
连接WebSocket...
用户ID: xxx
WebSocket连接状态: true
WebSocket监听器已设置
收到任务更新: {type: "task_progress", ...}
当前任务ID: xxx
消息任务ID: xxx
消息AI任务ID: xxx
处理当前任务的更新
更新进度: 50
收到任务更新: {type: "task_completed", ...}
任务完成
```

**错误日志（修复前）：**
```
收到任务更新: {type: "task_completed", ...}
任务ID不匹配，忽略此消息
```

---

## 相关修复

这次修复是之前 WebSocket 消息 type 字段修复的延续：

1. **之前修复** - 添加 type 字段
   - `backend/exercise_tasks.py`
   - `backend/course_design_tasks.py`
   - `backend/task_publisher.py`
   - `backend/encouragement_tasks.py`

2. **本次修复** - 任务ID匹配
   - `frontend/src/views/ai/ExerciseGenerate.vue`
   - `frontend/src/views/ai/CourseDesignGenerate.vue`
   - `frontend/src/views/ai/TeachingMaterialGenerate.vue` (已修复)

---

## 注意事项

1. **WebSocket 连接状态**
   - 确保 WebSocket 已连接
   - 检查浏览器控制台是否有连接错误

2. **任务ID格式**
   - 任务ID是字符串，不是数字
   - 使用 `===` 严格比较

3. **消息类型**
   - 确保监听了所有消息类型
   - `task_progress`, `task_completed`, `task_failed`, `task_update`

4. **调试技巧**
   - 使用 `console.log` 查看任务ID
   - 检查消息是否被接收
   - 检查任务ID是否匹配

---

## 文件清单

### 已修改的文件
1. `frontend/src/views/ai/ExerciseGenerate.vue`
2. `frontend/src/views/ai/CourseDesignGenerate.vue`
3. `frontend/src/views/ai/TeachingMaterialGenerate.vue` (之前已修复)

### 相关文件
1. `backend/exercise_tasks.py` - 练习题生成任务
2. `backend/course_design_tasks.py` - 课程设计生成任务
3. `backend/teaching_material_tasks.py` - 教学材料生成任务
4. `frontend/src/utils/websocket.js` - WebSocket 客户端

---

**最后更新**: 2025-11-16
