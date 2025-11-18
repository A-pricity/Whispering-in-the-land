# 测验AI生成题目进度显示修复

## 问题描述

用户报告：后端生成成功（返回 `progress: 100, status: 'completed'`），但前端生成测验AI生成题目界面还是最开始的样子，进度是0%。

## 问题分析

通过分析代码和日志，发现以下问题：

### 1. WebSocket消息类型不匹配

**后端发送的消息类型：**
```python
publish_task_update(user_id, {
    'type': 'task_update',  # ❌ 错误的类型
    'status': 'completed',
    ...
})
```

**前端监听的消息类型：**
```javascript
wsClient.on('task_progress', handleTaskProgress)
wsClient.on('task_completed', handleTaskCompleted)  // ✓ 正确的类型
wsClient.on('task_failed', handleTaskFailed)
```

前端监听 `task_completed`，但后端发送的是 `task_update`，导致前端无法接收到完成消息。

### 2. 缺少题目数据

后端完成消息中没有返回 `exercises` 数组，导致前端即使收到消息也无法显示生成的题目。

## 修复方案

### 1. 统一WebSocket消息类型 (backend/exercise_tasks.py)

修改所有 `publish_task_update` 调用，使用正确的消息类型：

- **进度消息**：`'type': 'task_progress'`
- **完成消息**：`'type': 'task_completed'`
- **失败消息**：`'type': 'task_failed'`

### 2. 返回生成的题目数据

在批量生成任务中：

```python
# 添加列表存储所有生成的题目
all_exercises = []

# 在保存题目时，同时添加到返回列表
for question_data in parsed_questions:
    exercise = Exercise(...)
    db.add(exercise)
    
    # 添加到返回列表
    all_exercises.append({
        'poetry_id': str(poetry_uuid),
        'poetry_title': poetry.title,
        'question_type': question_type,
        'question_text': question_data['question_text'],
        'content': question_data['question_text'],
        'options': question_data.get('options'),
        'correct_answer': question_data['correct_answer'],
        'explanation': question_data.get('explanation', ''),
        'difficulty': ...,
        'score': 10
    })

# 在完成消息中返回
publish_task_update(user_id, {
    'type': 'task_completed',
    'result': {
        'exercises': all_exercises  # ✓ 返回题目数据
    }
})
```

### 3. 增强前端错误处理 (frontend/src/components/quiz/QuestionGenerator.vue)

添加调试日志和更灵活的任务ID匹配：

```javascript
function handleTaskCompleted(data) {
  console.log('Received task_completed:', data)
  console.log('Current taskId:', taskId.value)
  
  // 同时检查 task_id 和 ai_task_id
  if (data.task_id === taskId.value || data.ai_task_id === taskId.value) {
    generating.value = false
    
    if (data.result && data.result.exercises) {
      generatedQuestions.value = data.result.exercises.map((q, index) => ({
        ...q,
        tempId: `temp_${Date.now()}_${index}`,
        score: q.score || 10
      }))
      
      ElMessage.success(`成功生成 ${generatedQuestions.value.length} 道题目`)
      emit('questions-generated', generatedQuestions.value)
    }
  }
}
```

## 修改的文件

1. **backend/exercise_tasks.py**
   - 修改 `generate_batch_exercises` 任务
   - 修改 `generate_exercises` 任务
   - 统一所有 WebSocket 消息类型
   - 添加题目数据返回

2. **frontend/src/components/quiz/QuestionGenerator.vue**
   - 增强 `handleTaskCompleted` 函数
   - 增强 `handleTaskProgress` 函数
   - 增强 `handleTaskFailed` 函数
   - 添加调试日志

## 测试验证

### 1. 重启服务

```bash
# 停止并重启 Celery worker
taskkill /F /IM celery.exe
cd backend
python -m celery -A tasks worker --loglevel=info --pool=solo
```

### 2. 测试步骤

1. 登录前端系统
2. 进入"测验管理"页面
3. 点击"新建测验"
4. 选择一首或多首诗词
5. 点击"AI生成题目"
6. 配置题目类型和数量
7. 点击"开始生成"

### 3. 预期结果

✅ 进度条从 0% 逐步增加到 100%
✅ 状态消息实时更新（"正在为《xxx》生成题目..."）
✅ 任务完成后显示"生成完成"
✅ 显示生成的题目列表
✅ 可以预览、编辑、删除题目
✅ 浏览器控制台输出调试日志

### 4. 调试信息

打开浏览器控制台（F12），查看以下日志：

```
Received task_progress: {type: "task_progress", progress: 50, ...}
Current taskId: cd0a3cef-bac2-49bf-8eb5-c34f65ad7b31
Received task_completed: {type: "task_completed", progress: 100, result: {...}}
Current taskId: cd0a3cef-bac2-49bf-8eb5-c34f65ad7b31
```

如果看到 "Task ID mismatch" 警告，说明任务ID不匹配，需要进一步调试。

## 相关技术

- **WebSocket**: 实时双向通信
- **Redis Pub/Sub**: 消息发布订阅
- **Celery**: 异步任务队列
- **Vue 3**: 前端框架

## 架构流程

```
Celery Task (exercise_tasks.py)
    ↓
publish_task_update()
    ↓
Redis Pub/Sub (task_updates:{user_id})
    ↓
Redis Subscriber (redis_subscriber.py)
    ↓
WebSocket Manager (websocket_manager.py)
    ↓
WebSocket Connection
    ↓
Frontend (QuestionGenerator.vue)
    ↓
handleTaskCompleted()
    ↓
显示生成的题目
```

## 注意事项

1. **确保 Redis 服务运行**：WebSocket 消息依赖 Redis Pub/Sub
2. **确保 Celery Worker 运行**：任务执行需要 Celery
3. **确保后端服务运行**：WebSocket 连接需要后端服务
4. **检查 WebSocket 连接**：前端需要成功建立 WebSocket 连接

## 故障排查

### 问题1：前端没有收到任何消息

**检查项：**
- Redis 服务是否运行
- 后端 Redis Subscriber 是否启动
- WebSocket 连接是否建立
- 浏览器控制台是否有错误

**解决方法：**
```bash
# 检查 Redis
redis-cli ping

# 检查后端日志
# 查找 "Redis subscriber started successfully"
# 查找 "WebSocket connected for user"
```

### 问题2：收到消息但进度不更新

**检查项：**
- 任务ID是否匹配
- 消息类型是否正确
- 浏览器控制台日志

**解决方法：**
查看控制台日志，确认 `data.task_id` 和 `taskId.value` 是否相同。

### 问题3：完成后没有显示题目

**检查项：**
- `data.result.exercises` 是否存在
- 题目数据格式是否正确

**解决方法：**
查看控制台日志中的 `data.result`，确认包含 `exercises` 数组。

## 总结

本次修复解决了前端无法接收后端任务完成消息的问题，主要通过：

1. 统一 WebSocket 消息类型命名
2. 在完成消息中返回生成的题目数据
3. 增强前端的错误处理和调试能力

修复后，用户可以实时看到题目生成进度，并在完成后立即查看和编辑生成的题目。
