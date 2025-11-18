# 诗词意境图像生成 API 参考文档

## 概述

本文档描述了诗词意境图像生成功能的所有 API 端点。所有端点都需要用户认证（Bearer Token）。

基础路径: `/api/v1/poetry-images`

## API 端点列表

### 1. 图像生成

#### 1.1 生成新图像

**端点**: `POST /api/v1/poetry-images/generate`

**描述**: 创建诗词意境图像生成任务

**请求体**:
```json
{
  "poetry_id": "uuid",
  "generation_type": "teacher_teaching|student_creative|knowledge_fusion",
  "user_description": "用户对诗词的理解描述（可选）",
  "knowledge_points": ["意象:月", "情感:思乡"],
  "style": "ink_wash|gongbi|oil_painting|modern_illustration|watercolor",
  "size": "1024x1024|1792x1024|1024x1792",
  "quality": "standard|hd",
  "provider": "modelscope|zhipu|openai"
}
```

**响应**:
```json
{
  "task_id": "uuid",
  "status": "pending",
  "message": "图像生成任务已创建"
}
```

**状态码**:
- 200: 成功创建任务
- 400: 请求参数验证失败
- 401: 未认证
- 500: 服务器错误

---

### 2. 图像再生成

#### 2.1 完全重新生成

**端点**: `POST /api/v1/poetry-images/{image_id}/regenerate`

**描述**: 基于现有图像和调整指令重新生成新版本

**请求体**:
```json
{
  "adjustment_instruction": "增加色彩饱和度，改变画面构图为近景",
  "regeneration_mode": "full",
  "style": "gongbi",
  "size": "1792x1024",
  "quality": "hd",
  "provider": "modelscope"
}
```

**响应**:
```json
{
  "task_id": "uuid",
  "status": "pending",
  "message": "图像再生成任务已创建"
}
```

#### 2.2 图像微调

**端点**: `POST /api/v1/poetry-images/{image_id}/refine`

**描述**: 对图像进行细微调整，保持整体风格不变

**请求体**:
```json
{
  "refinement_type": "adjust_color|adjust_composition|adjust_detail|adjust_lighting|adjust_atmosphere",
  "refinement_instruction": "让月光更明亮一些",
  "strength": 0.7
}
```

**响应**:
```json
{
  "task_id": "uuid",
  "status": "pending",
  "message": "图像微调任务已创建"
}
```

#### 2.3 局部重绘

**端点**: `POST /api/v1/poetry-images/{image_id}/inpaint`

**描述**: 对图像的特定区域进行重绘

**请求体**:
```json
{
  "mask_data": "base64编码的遮罩图像",
  "inpaint_instruction": "将这个区域的山改为更高耸的山峰",
  "mask_coordinates": {
    "x": 100,
    "y": 150,
    "width": 300,
    "height": 200
  }
}
```

**响应**:
```json
{
  "task_id": "uuid",
  "status": "pending",
  "message": "局部重绘任务已创建"
}
```

---

### 3. 图像查询

#### 3.1 获取图像列表

**端点**: `GET /api/v1/poetry-images`

**描述**: 获取用户的图像列表，支持筛选和分页

**查询参数**:
- `poetry_id` (可选): 诗词ID筛选
- `generation_type` (可选): 生成类型筛选
- `style` (可选): 艺术风格筛选
- `is_shared` (可选): 是否分享筛选
- `page` (默认: 1): 页码
- `page_size` (默认: 20, 最大: 100): 每页数量

**响应**:
```json
{
  "images": [
    {
      "id": "uuid",
      "poetry_id": "uuid",
      "poetry": {
        "id": "uuid",
        "title": "静夜思",
        "author": "李白"
      },
      "image_url": "https://...",
      "generation_type": "teacher_teaching",
      "style": "ink_wash",
      "size": "1024x1024",
      "quality": "hd",
      "knowledge_points": ["意象:月", "情感:思乡"],
      "version": 1,
      "view_count": 10,
      "created_at": "2024-01-01T00:00:00Z"
    }
  ],
  "total": 100,
  "page": 1,
  "page_size": 20
}
```

#### 3.2 获取图像详情

**端点**: `GET /api/v1/poetry-images/{image_id}`

**描述**: 获取图像的完整信息

**响应**:
```json
{
  "id": "uuid",
  "poetry_id": "uuid",
  "poetry": {
    "id": "uuid",
    "title": "静夜思",
    "author": "李白",
    "content": "床前明月光..."
  },
  "image_url": "https://...",
  "generation_type": "teacher_teaching",
  "prompt": "完整的图像生成提示词...",
  "user_description": "用户描述",
  "style": "ink_wash",
  "size": "1024x1024",
  "quality": "hd",
  "knowledge_points": ["意象:月", "情感:思乡"],
  "provider": "modelscope",
  "model_name": "wanx-v1",
  "parent_image_id": null,
  "version": 1,
  "adjustment_instruction": null,
  "regeneration_mode": null,
  "refinement_type": null,
  "is_shared_to_class": false,
  "class_id": null,
  "is_public": false,
  "generation_time": 12.5,
  "view_count": 10,
  "created_at": "2024-01-01T00:00:00Z",
  "updated_at": "2024-01-01T00:00:00Z"
}
```

**状态码**:
- 200: 成功
- 404: 图像不存在或无访问权限

#### 3.3 获取图像版本历史

**端点**: `GET /api/v1/poetry-images/{image_id}/versions`

**描述**: 获取图像的所有版本

**响应**:
```json
[
  {
    "id": "uuid",
    "version": 1,
    "image_url": "https://...",
    "adjustment_instruction": null,
    "created_at": "2024-01-01T00:00:00Z"
  },
  {
    "id": "uuid",
    "version": 2,
    "image_url": "https://...",
    "adjustment_instruction": "增加色彩饱和度",
    "regeneration_mode": "full",
    "created_at": "2024-01-01T01:00:00Z"
  }
]
```

---

### 4. 图像管理

#### 4.1 更新图像元数据

**端点**: `PATCH /api/v1/poetry-images/{image_id}`

**描述**: 更新图像的元数据（不包括图像本身）

**请求体**:
```json
{
  "user_description": "更新后的创作说明",
  "knowledge_points": ["意象:月", "情感:思乡", "背景:唐代"],
  "is_shared_to_class": true,
  "class_id": "uuid"
}
```

**响应**: 返回更新后的完整图像对象

**状态码**:
- 200: 成功更新
- 403: 无权限更新
- 404: 图像不存在

#### 4.2 删除图像

**端点**: `DELETE /api/v1/poetry-images/{image_id}`

**描述**: 删除指定的图像

**查询参数**:
- `delete_versions` (默认: false): 是否同时删除所有子版本

**响应**:
```json
{
  "message": "成功删除 1 个图像"
}
```

**状态码**:
- 200: 成功删除
- 403: 无权限删除
- 404: 图像不存在

#### 4.3 批量删除图像

**端点**: `POST /api/v1/poetry-images/batch-delete`

**描述**: 批量删除多个图像

**请求体**:
```json
{
  "image_ids": ["uuid1", "uuid2", "uuid3"],
  "delete_versions": false
}
```

**响应**:
```json
{
  "message": "成功删除 3 个图像"
}
```

#### 4.4 分享图像到班级

**端点**: `POST /api/v1/poetry-images/{image_id}/share`

**描述**: 将图像分享到班级（仅教师可用）

**请求体**:
```json
{
  "class_id": "uuid",
  "description": "这是李白《静夜思》的意境图"
}
```

**响应**:
```json
{
  "message": "图像已成功分享到班级"
}
```

**状态码**:
- 200: 成功分享
- 403: 无权限（非教师或非班级教师）
- 404: 图像或班级不存在

---

### 5. 任务状态查询

#### 5.1 查询任务状态

**端点**: `GET /api/v1/poetry-images/tasks/{task_id}`

**描述**: 查询图像生成任务的状态和进度

**响应**:
```json
{
  "task_id": "uuid",
  "status": "pending|processing|completed|failed",
  "progress": 50,
  "result_image_id": "uuid",
  "error_message": null,
  "created_at": "2024-01-01T00:00:00Z",
  "started_at": "2024-01-01T00:00:01Z",
  "completed_at": null
}
```

**状态码**:
- 200: 成功
- 404: 任务不存在或无访问权限

---

## 错误响应格式

所有错误响应遵循统一格式：

```json
{
  "error": {
    "code": "ERROR_CODE",
    "message": "错误描述",
    "details": "详细信息（可选）"
  },
  "request_id": "uuid"
}
```

## 认证

所有 API 端点都需要在请求头中包含有效的 JWT Token：

```
Authorization: Bearer <token>
```

## 速率限制

- 图像生成相关端点有速率限制
- 超过限制会返回 429 状态码

## WebSocket 通知

图像生成任务会通过 WebSocket 推送实时进度更新。连接到：

```
ws://your-domain/api/v1/ws/{user_id}
```

消息格式：
```json
{
  "type": "image_generation_progress",
  "task_id": "uuid",
  "status": "processing",
  "progress": 50,
  "message": "正在生成图像..."
}
```

## 示例代码

### Python 示例

```python
import requests

# 生成图像
response = requests.post(
    "http://localhost:8000/api/v1/poetry-images/generate",
    headers={"Authorization": f"Bearer {token}"},
    json={
        "poetry_id": "uuid",
        "generation_type": "teacher_teaching",
        "style": "ink_wash",
        "size": "1024x1024",
        "quality": "hd",
        "provider": "modelscope"
    }
)

task_id = response.json()["task_id"]

# 查询任务状态
status_response = requests.get(
    f"http://localhost:8000/api/v1/poetry-images/tasks/{task_id}",
    headers={"Authorization": f"Bearer {token}"}
)

print(status_response.json())
```

### JavaScript 示例

```javascript
// 生成图像
const response = await fetch('http://localhost:8000/api/v1/poetry-images/generate', {
  method: 'POST',
  headers: {
    'Authorization': `Bearer ${token}`,
    'Content-Type': 'application/json'
  },
  body: JSON.stringify({
    poetry_id: 'uuid',
    generation_type: 'teacher_teaching',
    style: 'ink_wash',
    size: '1024x1024',
    quality: 'hd',
    provider: 'modelscope'
  })
});

const { task_id } = await response.json();

// 查询任务状态
const statusResponse = await fetch(
  `http://localhost:8000/api/v1/poetry-images/tasks/${task_id}`,
  {
    headers: {
      'Authorization': `Bearer ${token}`
    }
  }
);

const status = await statusResponse.json();
console.log(status);
```

## 注意事项

1. **API 密钥配置**: 用户必须先配置相应的 AI 服务商 API 密钥才能使用图像生成功能
2. **异步处理**: 图像生成是异步操作，需要通过任务 ID 查询状态或监听 WebSocket 消息
3. **版本管理**: 重新生成的图像会创建新版本，保持与原图的关联
4. **权限控制**: 只有图像创建者可以更新和删除图像
5. **教师权限**: 只有教师可以将图像分享到班级
6. **内容审核**: 生成的图像会经过内容安全审核
7. **配额限制**: 用户的图像生成次数可能受到配额限制

## 相关文档

- [用户使用指南](./docs/POETRY_IMAGE_GENERATION_USER_GUIDE.md)
- [AI 服务配置指南](./docs/AI_SERVICE_CONFIGURATION_GUIDE.md)
- [WebSocket 使用文档](./WEBSOCKET_USAGE.md)
