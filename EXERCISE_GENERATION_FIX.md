# 练习题生成进度和跳转修复

## 问题描述

练习题生成时出现以下问题：
1. ✅ 后端成功生成并发送WebSocket消息
2. ❌ 前端卡在初始界面，进度不更新
3. ❌ 生成完成后没有跳转到练习题管理页面

## 问题原因

1. **字段名不匹配**：后端发送 `total_generated`，前端期望 `count`
2. **WebSocket连接缺少token**：部分页面没有传递认证token
3. **缺少跳转逻辑**：生成完成后没有自动跳转
4. **缺少调试日志**：无法追踪消息处理流程

## 已完成的修复

### 1. 修复WebSocket连接

**文件：** `frontend/src/views/ai/ExerciseGenerate.vue`

```javascript
// 连接WebSocket时传递token
function connectWebSocket() {
  console.log('连接WebSocket...')
  console.log('用户ID:', authStore.user.id)
  console.log('Token:', authStore.token ? '已设置' : '未设置')
  console.log('WebSocket连接状态:', wsClient.isConnected.value)
  
  if (!wsClient.isConnected.value) {
    wsClient.connect(authStore.user.id, authStore.token)
  }
  
  // 移除旧的监听器（如果存在）
  wsClient.off('task_update', handleTaskUpdate)
  // 添加新的监听器
  wsClient.on('task_update', handleTaskUpdate)
  
  console.log('WebSocket监听器已设置')
}
```

### 2. 修复消息处理和进度更新

```javascript
// 处理任务更新
function handleTaskUpdate(data) {
  console.log('收到任务更新:', data)
  
  if (data.task_id !== taskId.value) {
    console.log('任务ID不匹配，忽略此消息')
    return
  }
  
  taskStatus.value = data.status
  
  if (data.progress !== undefined) {
    progress.value = data.progress
    console.log('更新进度:', progress.value)
  }
  
  if (data.status === 'completed') {
    generating.value = false
    progress.value = 100
    // 兼容两种字段名
    generatedCount.value = data.result?.total_generated || data.result?.count || 0
    console.log('生成完成，题目数量:', generatedCount.value)
    ElMessage.success(`练习题生成成功！共生成 ${generatedCount.value} 道题目`)
    
    // 延迟2秒后跳转到练习题管理页面
    setTimeout(() => {
      router.push({
        name: 'ExerciseList',
        query: { poetry_id: form.value.poetry_id }
      })
    }, 2000)
  } else if (data.status === 'failed') {
    generating.value = false
    errorMessage.value = data.error || data.message || '生成失败'
    ElMessage.error('练习题生成失败: ' + errorMessage.value)
  }
}
```

### 3. 支持按诗词ID筛选

**文件：** `frontend/src/views/ai/ExerciseList.vue`

```javascript
onMounted(() => {
  // 从URL查询参数中获取诗词ID
  if (route.query.poetry_id) {
    filters.value.poetry_id = route.query.poetry_id
  }
  
  fetchExercises()
  fetchPoetryList()
})
```

## 功能流程

### 完整的用户体验流程

1. **开始生成**
   - 用户点击"开始生成"按钮
   - 显示"生成进度"卡片
   - 进度条显示 0%

2. **生成中**
   - WebSocket实时推送进度更新
   - 进度条从 0% → 30% → 60% → 90%
   - 显示当前状态："正在生成选择题..."

3. **生成完成**
   - 进度条达到 100%
   - 显示成功消息："练习题生成成功！共生成 10 道题目"
   - 2秒后自动跳转到练习题管理页面

4. **查看结果**
   - 自动筛选显示刚生成的诗词的练习题
   - 用户可以查看、编辑、删除题目

## 测试步骤

### 1. 准备工作

确保服务正在运行：
- ✅ 后端服务（FastAPI）
- ✅ Redis服务
- ✅ Celery Worker
- ✅ 前端服务（Vite）

### 2. 测试生成流程

1. **登录系统**
   - 使用教师或管理员账号登录

2. **进入生成页面**
   - 点击"AI生成" -> "生成练习题"

3. **配置生成参数**
   - 选择诗词：江南
   - 选择题型：
     - ✅ 选择题：5题
     - ✅ 填空题：3题
     - ✅ 简答题：2题
   - 难度：中等

4. **开始生成**
   - 点击"开始生成"按钮
   - 观察控制台日志

5. **观察进度**
   - 进度条应该实时更新
   - 显示当前状态信息

6. **等待完成**
   - 看到成功消息
   - 2秒后自动跳转

7. **验证结果**
   - 在练习题管理页面
   - 自动筛选显示"江南"的题目
   - 应该看到10道题目

### 3. 查看调试日志

**浏览器控制台应该显示：**

```
连接WebSocket...
用户ID: xxx-xxx-xxx
Token: 已设置
WebSocket连接状态: true
WebSocket监听器已设置
收到任务更新: {task_id: "...", status: "processing", progress: 30, ...}
更新进度: 30
收到任务更新: {task_id: "...", status: "processing", progress: 60, ...}
更新进度: 60
收到任务更新: {task_id: "...", status: "processing", progress: 90, ...}
更新进度: 90
收到任务更新: {task_id: "...", status: "completed", progress: 100, ...}
更新进度: 100
生成完成，题目数量: 10
```

**Celery日志应该显示：**

```
[INFO] Task exercise_tasks.generate_exercises[xxx] received
[INFO] Starting exercise generation for poetry: 江南
[INFO] Generating 5 choice questions...
[INFO] Generating 3 fill_blank questions...
[INFO] Generating 2 short_answer questions...
[INFO] Task exercise_tasks.generate_exercises[xxx] succeeded
```

## 故障排除

### 问题1：进度不更新

**检查项：**
1. WebSocket是否连接成功？
   - 查看浏览器控制台
   - 应该看到 "WebSocket连接已建立"

2. 是否收到消息？
   - 查看控制台日志
   - 应该看到 "收到任务更新"

3. 任务ID是否匹配？
   - 检查日志中的task_id
   - 确保前后端使用相同的ID

**解决方案：**
```javascript
// 在浏览器控制台执行
console.log('WebSocket状态:', wsClient.isConnected.value)
console.log('当前任务ID:', taskId.value)
```

### 问题2：没有自动跳转

**检查项：**
1. 是否收到completed状态？
2. 是否有JavaScript错误？
3. 路由是否正确配置？

**解决方案：**
- 检查浏览器控制台的错误信息
- 确认 `ExerciseList` 路由已配置
- 手动访问 `/exercises` 测试路由

### 问题3：跳转后没有筛选

**检查项：**
1. URL中是否包含 `poetry_id` 参数？
2. 练习题列表是否正确读取参数？

**解决方案：**
```javascript
// 在练习题列表页面的控制台执行
console.log('URL参数:', route.query)
console.log('筛选条件:', filters.value)
```

## 后端消息格式

后端发送的WebSocket消息格式：

```json
{
  "type": "task_update",
  "task_id": "824d3293-26ea-4f24-ae19-117d29223252",
  "ai_task_id": "9cbc0020-62c3-4b91-93e8-9dbbff96d0d3",
  "status": "completed",
  "progress": 100,
  "message": "练习题生成完成！共生成10道题目",
  "result": {
    "total_generated": 10,
    "poetry_title": "江南",
    "question_types": [
      {"type": "choice", "count": 5},
      {"type": "fill_blank", "count": 3},
      {"type": "short_answer", "count": 2}
    ]
  }
}
```

## 前端处理逻辑

```javascript
// 1. 接收消息
wsClient.on('task_update', handleTaskUpdate)

// 2. 处理消息
function handleTaskUpdate(data) {
  // 验证任务ID
  if (data.task_id !== taskId.value) return
  
  // 更新状态和进度
  taskStatus.value = data.status
  progress.value = data.progress
  
  // 处理完成状态
  if (data.status === 'completed') {
    // 显示成功消息
    ElMessage.success('生成成功')
    
    // 跳转到管理页面
    router.push({
      name: 'ExerciseList',
      query: { poetry_id: form.value.poetry_id }
    })
  }
}
```

## 性能优化

1. **延迟跳转**：给用户2秒时间看到成功消息
2. **自动筛选**：跳转后自动筛选对应诗词的题目
3. **移除旧监听器**：避免重复监听导致的问题
4. **调试日志**：便于开发和调试

## 用户体验改进

1. ✅ **实时进度**：用户可以看到生成进度
2. ✅ **状态提示**：显示当前正在做什么
3. ✅ **自动跳转**：无需手动导航
4. ✅ **智能筛选**：直接显示相关题目
5. ✅ **成功反馈**：明确的成功提示

## 相关文件

- `frontend/src/views/ai/ExerciseGenerate.vue` - 生成页面
- `frontend/src/views/ai/ExerciseList.vue` - 管理页面
- `frontend/src/utils/websocket.js` - WebSocket客户端
- `backend/exercise_tasks.py` - 后端任务
- `backend/task_publisher.py` - 消息推送

## 更新日志

### 2024-11-13
- ✅ 修复WebSocket连接缺少token
- ✅ 修复消息字段名不匹配
- ✅ 添加自动跳转功能
- ✅ 添加按诗词ID筛选
- ✅ 添加详细的调试日志
- ✅ 改进用户体验流程
