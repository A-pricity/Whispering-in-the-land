# 批量生成练习题API文档

## 概述

批量生成练习题API允许教师为多首诗词同时生成练习题，支持自定义题型数量和难度配置。该API使用异步任务处理，并通过WebSocket实时推送生成进度。

## API端点

### POST /api/v1/exercises/generate-batch

为多首诗词批量生成练习题。

**权限要求：** 教师角色

**请求头：**
```
Authorization: Bearer <access_token>
Content-Type: application/json
```

**请求体：**
```json
{
  "poetry_ids": [
    "uuid1",
    "uuid2",
    "uuid3"
  ],
  "question_config": {
    "choice_count": 5,
    "fill_blank_count": 3,
    "short_answer_count": 2,
    "difficulty": "medium",
    "custom_requirements": "重点考查诗词理解和意境分析"
  }
}
```

**参数说明：**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| poetry_ids | array[UUID] | 是 | 诗词ID列表，至少包含1首诗词 |
| question_config | object | 是 | 题目生成配置 |
| question_config.choice_count | integer | 否 | 每首诗词生成的选择题数量（默认0） |
| question_config.fill_blank_count | integer | 否 | 每首诗词生成的填空题数量（默认0） |
| question_config.short_answer_count | integer | 否 | 每首诗词生成的简答题数量（默认0） |
| question_config.difficulty | string | 否 | 难度等级：easy/medium/hard（默认medium） |
| question_config.custom_requirements | string | 否 | 自定义生成要求 |

**注意：** 至少需要设置一种题型的数量大于0。

**响应（202 Accepted）：**
```json
{
  "message": "批量生成任务已启动，将为3首诗词生成练习题...",
  "task_id": "celery-task-id",
  "ai_task_id": "ai-task-uuid",
  "poetry_id": "first-poetry-uuid"
}
```

**错误响应：**

- **400 Bad Request** - 参数验证失败
  ```json
  {
    "detail": "至少需要生成一种类型的题目"
  }
  ```

- **401 Unauthorized** - 未授权访问
  ```json
  {
    "detail": "Not authenticated"
  }
  ```

- **403 Forbidden** - 权限不足（非教师角色）
  ```json
  {
    "detail": "需要教师权限"
  }
  ```

- **404 Not Found** - 诗词不存在或无权访问
  ```json
  {
    "detail": "部分诗词不存在或您无权访问"
  }
  ```

## WebSocket进度推送

批量生成任务会通过WebSocket实时推送进度更新。

**WebSocket连接：**
```
ws://your-domain/api/v1/ws/{user_id}
```

**进度消息格式：**

### 1. 任务开始
```json
{
  "task_id": "celery-task-id",
  "ai_task_id": "ai-task-uuid",
  "status": "processing",
  "progress": 0,
  "message": "开始为3首诗词批量生成练习题...",
  "poetry_count": 3,
  "completed_count": 0
}
```

### 2. 处理中
```json
{
  "task_id": "celery-task-id",
  "ai_task_id": "ai-task-uuid",
  "status": "processing",
  "progress": 30,
  "message": "正在为《静夜思》生成题目... (1/3)",
  "poetry_count": 3,
  "completed_count": 0,
  "current_poetry": "静夜思"
}
```

### 3. 任务完成
```json
{
  "task_id": "celery-task-id",
  "ai_task_id": "ai-task-uuid",
  "status": "completed",
  "progress": 100,
  "message": "批量生成完成！共为3首诗词生成了30道题目",
  "result": {
    "total_generated": 30,
    "total_poetries": 3,
    "success_count": 3,
    "failed_count": 0,
    "success_poetries": [
      {
        "poetry_id": "uuid1",
        "poetry_title": "静夜思",
        "generated_count": 10
      },
      {
        "poetry_id": "uuid2",
        "poetry_title": "春晓",
        "generated_count": 10
      },
      {
        "poetry_id": "uuid3",
        "poetry_title": "登鹳雀楼",
        "generated_count": 10
      }
    ],
    "failed_poetries": []
  }
}
```

### 4. 任务失败
```json
{
  "task_id": "celery-task-id",
  "ai_task_id": "ai-task-uuid",
  "status": "failed",
  "progress": 0,
  "message": "批量生成失败: 错误信息",
  "error": "详细错误信息"
}
```

## 使用示例

### Python示例

```python
import requests
import json

# 1. 登录获取token
login_response = requests.post(
    "http://your-domain/api/v1/auth/login",
    json={
        "username": "teacher",
        "password": "password"
    }
)
token = login_response.json()["access_token"]

# 2. 触发批量生成
batch_response = requests.post(
    "http://your-domain/api/v1/exercises/generate-batch",
    headers={"Authorization": f"Bearer {token}"},
    json={
        "poetry_ids": [
            "uuid1",
            "uuid2",
            "uuid3"
        ],
        "question_config": {
            "choice_count": 5,
            "fill_blank_count": 3,
            "short_answer_count": 2,
            "difficulty": "medium"
        }
    }
)

print(f"任务已启动: {batch_response.json()['task_id']}")

# 3. 通过WebSocket监听进度（需要websocket-client库）
import websocket

def on_message(ws, message):
    data = json.loads(message)
    print(f"进度: {data['progress']}% - {data['message']}")
    
    if data['status'] == 'completed':
        print(f"生成完成！共生成 {data['result']['total_generated']} 道题目")
        ws.close()

ws = websocket.WebSocketApp(
    f"ws://your-domain/api/v1/ws/{user_id}",
    on_message=on_message
)
ws.run_forever()
```

### JavaScript示例

```javascript
// 1. 触发批量生成
const response = await fetch('/api/v1/exercises/generate-batch', {
  method: 'POST',
  headers: {
    'Authorization': `Bearer ${token}`,
    'Content-Type': 'application/json'
  },
  body: JSON.stringify({
    poetry_ids: ['uuid1', 'uuid2', 'uuid3'],
    question_config: {
      choice_count: 5,
      fill_blank_count: 3,
      short_answer_count: 2,
      difficulty: 'medium',
      custom_requirements: '重点考查诗词理解'
    }
  })
});

const { task_id, ai_task_id } = await response.json();
console.log('任务已启动:', task_id);

// 2. 监听WebSocket进度
const ws = new WebSocket(`ws://your-domain/api/v1/ws/${userId}`);

ws.onmessage = (event) => {
  const data = JSON.parse(event.data);
  
  if (data.ai_task_id === ai_task_id) {
    console.log(`进度: ${data.progress}% - ${data.message}`);
    
    if (data.status === 'completed') {
      console.log('生成完成！', data.result);
      ws.close();
    } else if (data.status === 'failed') {
      console.error('生成失败:', data.error);
      ws.close();
    }
  }
};
```

## 任务处理流程

1. **验证请求参数**
   - 验证诗词ID列表不为空
   - 验证至少有一种题型数量大于0
   - 验证所有诗词存在且用户有权访问

2. **创建AI任务记录**
   - 在数据库中创建任务记录
   - 记录输入参数和配置

3. **触发Celery异步任务**
   - 将任务提交到Celery队列
   - 返回任务ID给客户端

4. **异步处理**
   - 逐个诗词生成题目
   - 每完成一首诗词推送进度更新
   - 记录成功和失败的诗词

5. **完成处理**
   - 更新AI任务记录状态
   - 推送最终结果
   - 触发成就检查

## 性能考虑

- **并发处理：** 每首诗词的题目生成是串行的，但可以通过Celery worker数量控制并发
- **超时设置：** 建议设置合理的任务超时时间（如30分钟）
- **批量大小：** 建议每次批量生成不超过10首诗词
- **重试机制：** AI调用失败会自动重试最多3次

## 错误处理

批量生成任务采用"尽力而为"策略：

- 如果某首诗词生成失败，会记录错误并继续处理其他诗词
- 最终结果会包含成功和失败的详细信息
- 只有在所有诗词都失败时，任务才会标记为失败

## 相关API

- `GET /api/v1/exercises` - 查询生成的练习题
- `GET /api/v1/ai-tasks/{task_id}` - 查询任务状态
- `POST /api/v1/exercises` - 单首诗词生成（原有接口）

## 更新日志

### v1.0.0 (2024-11-14)
- 初始版本
- 支持批量生成练习题
- 支持WebSocket进度推送
- 支持自定义题型配置
