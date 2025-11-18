# 批量生成练习题 - 快速开始

## 快速示例

### 1. 基本用法

```python
import requests

# 登录
response = requests.post("http://localhost:8000/api/v1/auth/login", json={
    "username": "teacher",
    "password": "password"
})
token = response.json()["access_token"]

# 批量生成
response = requests.post(
    "http://localhost:8000/api/v1/exercises/generate-batch",
    headers={"Authorization": f"Bearer {token}"},
    json={
        "poetry_ids": [
            "uuid-1",
            "uuid-2",
            "uuid-3"
        ],
        "question_config": {
            "choice_count": 5,
            "fill_blank_count": 3,
            "short_answer_count": 2,
            "difficulty": "medium"
        }
    }
)

print(response.json())
# {
#   "message": "批量生成任务已启动，将为3首诗词生成练习题...",
#   "task_id": "...",
#   "ai_task_id": "...",
#   "poetry_id": "..."
# }
```

### 2. 前端集成（Vue 3）

```vue
<template>
  <div>
    <el-button @click="startBatchGeneration">批量生成</el-button>
    <el-progress :percentage="progress" />
    <p>{{ statusMessage }}</p>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useWebSocket } from '@/composables/useWebSocket'

const progress = ref(0)
const statusMessage = ref('')
const { connect, on } = useWebSocket()

onMounted(() => {
  connect()
  on('task_update', handleTaskUpdate)
})

async function startBatchGeneration() {
  const response = await fetch('/api/v1/exercises/generate-batch', {
    method: 'POST',
    headers: {
      'Authorization': `Bearer ${token}`,
      'Content-Type': 'application/json'
    },
    body: JSON.stringify({
      poetry_ids: selectedPoetries.value.map(p => p.id),
      question_config: {
        choice_count: 5,
        fill_blank_count: 3,
        short_answer_count: 2,
        difficulty: 'medium'
      }
    })
  })
  
  const data = await response.json()
  currentTaskId.value = data.ai_task_id
}

function handleTaskUpdate(data) {
  if (data.ai_task_id === currentTaskId.value) {
    progress.value = data.progress
    statusMessage.value = data.message
    
    if (data.status === 'completed') {
      ElMessage.success(`生成完成！共生成${data.result.total_generated}道题目`)
    }
  }
}
</script>
```

## 配置选项

### 题型配置

```javascript
{
  "choice_count": 5,        // 选择题数量（0-10）
  "fill_blank_count": 3,    // 填空题数量（0-10）
  "short_answer_count": 2,  // 简答题数量（0-10）
  "difficulty": "medium",   // 难度：easy/medium/hard
  "custom_requirements": "重点考查..." // 自定义要求（可选）
}
```

### 难度等级

- `easy` - 简单：基础知识和理解
- `medium` - 中等：综合分析和应用
- `hard` - 困难：深度理解和创新思维

## WebSocket消息

### 监听进度

```javascript
const ws = new WebSocket(`ws://localhost:8000/api/v1/ws/${userId}`)

ws.onmessage = (event) => {
  const data = JSON.parse(event.data)
  
  switch(data.status) {
    case 'processing':
      console.log(`进度: ${data.progress}%`)
      console.log(`当前: ${data.current_poetry}`)
      break
      
    case 'completed':
      console.log('完成！', data.result)
      break
      
    case 'failed':
      console.error('失败:', data.error)
      break
  }
}
```

## 常见问题

### Q: 如何知道任务完成了？

A: 通过WebSocket监听，当收到 `status: 'completed'` 消息时表示完成。

### Q: 如果某首诗词生成失败怎么办？

A: 任务会继续处理其他诗词，最终结果中会包含失败信息：
```json
{
  "result": {
    "success_count": 2,
    "failed_count": 1,
    "failed_poetries": [
      {
        "poetry_id": "...",
        "poetry_title": "...",
        "error": "错误原因"
      }
    ]
  }
}
```

### Q: 可以同时生成多少首诗词？

A: 建议不超过10首，以确保合理的处理时间和资源使用。

### Q: 生成需要多长时间？

A: 取决于诗词数量和题目数量，通常每首诗词需要30-60秒。

## 错误处理

```javascript
try {
  const response = await fetch('/api/v1/exercises/generate-batch', {
    method: 'POST',
    headers: {
      'Authorization': `Bearer ${token}`,
      'Content-Type': 'application/json'
    },
    body: JSON.stringify(requestData)
  })
  
  if (!response.ok) {
    const error = await response.json()
    throw new Error(error.detail)
  }
  
  const data = await response.json()
  // 处理成功响应
  
} catch (error) {
  console.error('批量生成失败:', error.message)
  ElMessage.error(error.message)
}
```

## 最佳实践

1. **批量大小控制**
   - 建议每次不超过10首诗词
   - 大批量可以分多次处理

2. **进度显示**
   - 使用进度条显示整体进度
   - 显示当前处理的诗词名称
   - 显示已完成/总数

3. **错误提示**
   - 显示失败的诗词列表
   - 提供重试选项
   - 记录错误日志

4. **用户体验**
   - 生成过程中禁用相关操作
   - 提供取消功能（可选）
   - 完成后自动刷新题目列表

## 相关API

- `GET /api/v1/exercises` - 查询生成的题目
- `GET /api/v1/ai-tasks/{task_id}` - 查询任务状态
- `POST /api/v1/exercises` - 单首诗词生成

## 更多信息

详细文档请参考：`BATCH_GENERATION_API.md`
