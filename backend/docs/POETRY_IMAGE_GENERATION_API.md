# 诗词意境图像生成 API 文档

## 概述

诗词意境图像生成功能提供了一套完整的RESTful API，支持教师和学生为古诗词生成意境图像、管理图像版本、进行图像微调和局部重绘等操作。

**基础URL**: `/api/poetry-images`

**认证方式**: Bearer Token (JWT)

**支持的AI服务商**:
- 魔搭 (ModelScope)
- 智谱 (Zhipu CogView)
- OpenAI (DALL-E)

---

## 目录

1. [图像生成](#1-图像生成)
2. [图像查询](#2-图像查询)
3. [图像再生成](#3-图像再生成)
4. [图像微调](#4-图像微调)
5. [图像局部重绘](#5-图像局部重绘)
6. [图像管理](#6-图像管理)
7. [版本管理](#7-版本管理)
8. [任务状态查询](#8-任务状态查询)
9. [数据模型](#9-数据模型)
10. [错误处理](#10-错误处理)

---

## 1. 图像生成

### 1.1 生成诗词意境图像

创建一个新的图像生成任务。

**端点**: `POST /api/poetry-images/generate`

**权限**: 需要认证

**请求头**:
```
Authorization: Bearer <token>
Content-Type: application/json
```

**请求体**:
```json
{
  "poetry_id": "uuid",
  "generation_type": "teacher_teaching",
  "user_description": "强调月光的清冷感，营造思乡氛围",
  "style": "ink_wash",
  "size": "1024x1024",
  "quality": "hd",
  "knowledge_points": ["意象:月", "情感:思乡"],
  "provider": "modelscope"
}
```


**参数说明**:

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| poetry_id | string (UUID) | 是 | 诗词ID |
| generation_type | string | 是 | 生成类型: `teacher_teaching`, `student_creative`, `knowledge_fusion` |
| user_description | string | 否 | 用户对诗词的理解和想法描述 |
| style | string | 是 | 艺术风格: `ink_wash`, `gongbi`, `oil_painting`, `modern_illustration`, `watercolor` |
| size | string | 是 | 图像尺寸: `1024x1024`, `1792x1024`, `1024x1792` |
| quality | string | 是 | 图像质量: `standard`, `hd` |
| knowledge_points | array | 否 | 知识点列表，格式: `["类型:值", ...]` |
| provider | string | 是 | AI服务商: `modelscope`, `zhipu`, `openai` |

**响应示例** (200 OK):
```json
{
  "task_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "pending",
  "message": "图像生成任务已创建"
}
```

**错误响应** (400 Bad Request):
```json
{
  "error": {
    "code": "API_KEY_NOT_FOUND",
    "message": "未找到modelscope的有效API密钥，请先配置",
    "provider": "modelscope",
    "retry_allowed": false
  }
}
```

---

## 2. 图像查询

### 2.1 获取图像列表

获取当前用户的所有诗词意境图像，支持筛选和分页。

**端点**: `GET /api/poetry-images`

**权限**: 需要认证

**查询参数**:

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| poetry_id | string (UUID) | 否 | 按诗词ID筛选 |
| generation_type | string | 否 | 按生成类型筛选 |
| style | string | 否 | 按艺术风格筛选 |
| page | integer | 否 | 页码，默认1 |
| page_size | integer | 否 | 每页数量，默认20，最大100 |


**请求示例**:
```
GET /api/poetry-images?poetry_id=550e8400-e29b-41d4-a716-446655440000&page=1&page_size=20
```

**响应示例** (200 OK):
```json
{
  "images": [
    {
      "id": "660e8400-e29b-41d4-a716-446655440001",
      "poetry_id": "550e8400-e29b-41d4-a716-446655440000",
      "poetry": {
        "id": "550e8400-e29b-41d4-a716-446655440000",
        "title": "静夜思",
        "author": "李白",
        "dynasty": "唐"
      },
      "image_url": "https://example.com/images/poetry_image_001.jpg",
      "generation_type": "teacher_teaching",
      "style": "ink_wash",
      "size": "1024x1024",
      "quality": "hd",
      "version": 1,
      "knowledge_points": ["意象:月", "情感:思乡"],
      "provider": "modelscope",
      "generation_time": 45.2,
      "created_at": "2024-01-15T10:30:00Z"
    }
  ],
  "total": 15,
  "page": 1,
  "page_size": 20
}
```

### 2.2 获取图像详情

获取指定图像的详细信息。

**端点**: `GET /api/poetry-images/{image_id}`

**权限**: 需要认证，只能查看自己的图像或公开分享的图像

**路径参数**:
- `image_id`: 图像ID (UUID)

**响应示例** (200 OK):
```json
{
  "id": "660e8400-e29b-41d4-a716-446655440001",
  "poetry": {
    "id": "550e8400-e29b-41d4-a716-446655440000",
    "title": "静夜思",
    "author": "李白",
    "dynasty": "唐",
    "content": "床前明月光，疑是地上霜。举头望明月，低头思故乡。"
  },
  "image_url": "https://example.com/images/poetry_image_001.jpg",
  "generation_type": "teacher_teaching",
  "prompt": "创作一幅水墨画风格的中国古典诗词意境图...",
  "user_description": "强调月光的清冷感",
  "style": "ink_wash",
  "size": "1024x1024",
  "quality": "hd",
  "knowledge_points": ["意象:月", "情感:思乡"],
  "provider": "modelscope",
  "model_name": "wanx-v1",
  "version": 2,
  "parent_image_id": "660e8400-e29b-41d4-a716-446655440000",
  "adjustment_instruction": "增加色彩饱和度",
  "generation_time": 45.2,
  "view_count": 12,
  "is_shared_to_class": true,
  "class_id": "770e8400-e29b-41d4-a716-446655440002",
  "created_at": "2024-01-15T10:30:00Z",
  "updated_at": "2024-01-15T10:35:00Z"
}
```


---

## 3. 图像再生成

### 3.1 完全重新生成

基于原图像创建一个新版本，可以修改参数和添加调整指令。

**端点**: `POST /api/poetry-images/{image_id}/regenerate`

**权限**: 需要认证，只能操作自己的图像

**路径参数**:
- `image_id`: 父图像ID (UUID)

**请求体**:
```json
{
  "adjustment_instruction": "增加色彩饱和度，改变画面构图为近景",
  "style": "gongbi",
  "size": "1792x1024",
  "quality": "hd",
  "regeneration_mode": "full"
}
```

**参数说明**:

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| adjustment_instruction | string | 是 | 调整指令，描述希望如何改变图像 |
| style | string | 否 | 新的艺术风格，不填则使用原图风格 |
| size | string | 否 | 新的图像尺寸，不填则使用原图尺寸 |
| quality | string | 否 | 新的图像质量，不填则使用原图质量 |
| regeneration_mode | string | 否 | 再生成模式，默认`full` |

**响应示例** (200 OK):
```json
{
  "task_id": "880e8400-e29b-41d4-a716-446655440003",
  "status": "pending",
  "message": "图像再生成任务已创建"
}
```

---

## 4. 图像微调

### 4.1 微调优化

对图像进行细微调整，保持整体风格不变。

**端点**: `POST /api/poetry-images/{image_id}/refine`

**权限**: 需要认证，只能操作自己的图像

**路径参数**:
- `image_id`: 父图像ID (UUID)

**请求体**:
```json
{
  "refinement_type": "adjust_color",
  "refinement_instruction": "让月光更明亮一些，增加画面的温暖感",
  "strength": 0.7
}
```

**参数说明**:

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| refinement_type | string | 是 | 微调类型: `adjust_color`, `adjust_composition`, `adjust_detail`, `adjust_lighting`, `adjust_atmosphere` |
| refinement_instruction | string | 是 | 微调指令 |
| strength | float | 否 | 微调强度 (0-1)，默认0.7 |


**微调类型说明**:
- `adjust_color`: 调整色彩（饱和度、色调、明暗等）
- `adjust_composition`: 调整构图（视角、布局等）
- `adjust_detail`: 调整细节（清晰度、纹理等）
- `adjust_lighting`: 调整光影（光线方向、强度等）
- `adjust_atmosphere`: 调整氛围（整体感觉、情绪等）

**响应示例** (200 OK):
```json
{
  "task_id": "990e8400-e29b-41d4-a716-446655440004",
  "status": "pending",
  "message": "图像微调任务已创建"
}
```

---

## 5. 图像局部重绘

### 5.1 局部重绘

对图像的特定区域进行重绘，保持其他区域不变。

**端点**: `POST /api/poetry-images/{image_id}/inpaint`

**权限**: 需要认证，只能操作自己的图像

**路径参数**:
- `image_id`: 父图像ID (UUID)

**请求体**:
```json
{
  "mask_data": "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAA...",
  "inpaint_instruction": "将这个区域的山改为更高耸的山峰，增加云雾缭绕的效果",
  "mask_coordinates": {
    "x": 100,
    "y": 150,
    "width": 300,
    "height": 200
  },
  "strength": 0.8
}
```

**参数说明**:

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| mask_data | string | 是 | Base64编码的遮罩图像数据 |
| inpaint_instruction | string | 是 | 重绘指令，描述要在标记区域生成什么 |
| mask_coordinates | object | 否 | 遮罩区域坐标信息（用于记录） |
| strength | float | 否 | 重绘强度 (0-1)，默认0.8 |

**响应示例** (200 OK):
```json
{
  "task_id": "aa0e8400-e29b-41d4-a716-446655440005",
  "status": "pending",
  "message": "局部重绘任务已创建"
}
```

---

## 6. 图像管理

### 6.1 更新图像元数据

更新图像的元数据（不包括图像本身）。

**端点**: `PATCH /api/poetry-images/{image_id}`

**权限**: 需要认证，只能操作自己的图像

**路径参数**:
- `image_id`: 图像ID (UUID)

**请求体**:
```json
{
  "user_description": "更新后的创作说明",
  "knowledge_points": ["意象:月", "情感:思乡", "背景:唐代"],
  "is_shared_to_class": true,
  "class_id": "770e8400-e29b-41d4-a716-446655440002"
}
```


**参数说明**:

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| user_description | string | 否 | 用户创作说明 |
| knowledge_points | array | 否 | 知识点标签列表 |
| is_shared_to_class | boolean | 否 | 是否分享到班级 |
| class_id | string (UUID) | 否 | 班级ID（分享时需要） |

**响应示例** (200 OK):
```json
{
  "id": "660e8400-e29b-41d4-a716-446655440001",
  "user_description": "更新后的创作说明",
  "knowledge_points": ["意象:月", "情感:思乡", "背景:唐代"],
  "is_shared_to_class": true,
  "class_id": "770e8400-e29b-41d4-a716-446655440002",
  "updated_at": "2024-01-15T11:00:00Z"
}
```

### 6.2 删除图像

删除指定的图像。

**端点**: `DELETE /api/poetry-images/{image_id}`

**权限**: 需要认证，只能删除自己的图像

**路径参数**:
- `image_id`: 图像ID (UUID)

**查询参数**:

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| delete_versions | boolean | 否 | 是否同时删除所有子版本，默认false |

**请求示例**:
```
DELETE /api/poetry-images/660e8400-e29b-41d4-a716-446655440001?delete_versions=true
```

**响应示例** (200 OK):
```json
{
  "message": "图像已删除",
  "deleted_count": 3
}
```

### 6.3 批量删除图像

批量删除多个图像。

**端点**: `POST /api/poetry-images/batch-delete`

**权限**: 需要认证，只能删除自己的图像

**请求体**:
```json
{
  "image_ids": [
    "660e8400-e29b-41d4-a716-446655440001",
    "660e8400-e29b-41d4-a716-446655440002",
    "660e8400-e29b-41d4-a716-446655440003"
  ],
  "delete_versions": false
}
```

**响应示例** (200 OK):
```json
{
  "message": "批量删除完成",
  "deleted_count": 3,
  "failed_ids": []
}
```

### 6.4 分享图像到班级

将图像分享到指定班级（仅教师可用）。

**端点**: `POST /api/poetry-images/{image_id}/share`

**权限**: 需要认证，仅教师角色

**路径参数**:
- `image_id`: 图像ID (UUID)

**请求体**:
```json
{
  "class_id": "770e8400-e29b-41d4-a716-446655440002",
  "description": "这是李白《静夜思》的意境图，请大家欣赏"
}
```


**响应示例** (200 OK):
```json
{
  "message": "图像已分享到班级",
  "image_id": "660e8400-e29b-41d4-a716-446655440001"
}
```

---

## 7. 版本管理

### 7.1 获取图像版本历史

获取指定图像的所有版本。

**端点**: `GET /api/poetry-images/{image_id}/versions`

**权限**: 需要认证，只能查看自己的图像版本

**路径参数**:
- `image_id`: 图像ID (UUID)，可以是任意版本的ID

**响应示例** (200 OK):
```json
[
  {
    "id": "660e8400-e29b-41d4-a716-446655440000",
    "version": 1,
    "image_url": "https://example.com/images/v1.jpg",
    "style": "ink_wash",
    "parent_image_id": null,
    "adjustment_instruction": null,
    "regeneration_mode": null,
    "created_at": "2024-01-15T10:00:00Z"
  },
  {
    "id": "660e8400-e29b-41d4-a716-446655440001",
    "version": 2,
    "image_url": "https://example.com/images/v2.jpg",
    "style": "gongbi",
    "parent_image_id": "660e8400-e29b-41d4-a716-446655440000",
    "adjustment_instruction": "增加色彩饱和度",
    "regeneration_mode": "full",
    "created_at": "2024-01-15T10:30:00Z"
  },
  {
    "id": "660e8400-e29b-41d4-a716-446655440002",
    "version": 3,
    "image_url": "https://example.com/images/v3.jpg",
    "style": "gongbi",
    "parent_image_id": "660e8400-e29b-41d4-a716-446655440001",
    "adjustment_instruction": "让月光更明亮",
    "regeneration_mode": "refine",
    "refinement_type": "adjust_lighting",
    "created_at": "2024-01-15T11:00:00Z"
  }
]
```

---

## 8. 任务状态查询

### 8.1 查询任务状态

查询图像生成任务的当前状态和进度。

**端点**: `GET /api/poetry-images/tasks/{task_id}`

**权限**: 需要认证，只能查询自己的任务

**路径参数**:
- `task_id`: 任务ID (UUID)

**响应示例** (200 OK):

任务进行中:
```json
{
  "task_id": "880e8400-e29b-41d4-a716-446655440003",
  "status": "processing",
  "progress": 65,
  "message": "正在生成图像...",
  "result_image_id": null,
  "error_message": null,
  "created_at": "2024-01-15T10:00:00Z",
  "started_at": "2024-01-15T10:00:05Z"
}
```

任务完成:
```json
{
  "task_id": "880e8400-e29b-41d4-a716-446655440003",
  "status": "completed",
  "progress": 100,
  "message": "图像生成完成",
  "result_image_id": "660e8400-e29b-41d4-a716-446655440001",
  "error_message": null,
  "created_at": "2024-01-15T10:00:00Z",
  "started_at": "2024-01-15T10:00:05Z",
  "completed_at": "2024-01-15T10:01:30Z"
}
```


任务失败:
```json
{
  "task_id": "880e8400-e29b-41d4-a716-446655440003",
  "status": "failed",
  "progress": 30,
  "message": "图像生成失败",
  "result_image_id": null,
  "error_message": "API调用超时，请稍后重试",
  "created_at": "2024-01-15T10:00:00Z",
  "started_at": "2024-01-15T10:00:05Z",
  "completed_at": "2024-01-15T10:05:00Z"
}
```

**任务状态说明**:
- `pending`: 等待处理
- `processing`: 处理中
- `completed`: 已完成
- `failed`: 失败

---

## 9. 数据模型

### 9.1 PoetryImage 对象

```json
{
  "id": "string (UUID)",
  "poetry_id": "string (UUID)",
  "user_id": "string (UUID)",
  "poetry": {
    "id": "string (UUID)",
    "title": "string",
    "author": "string",
    "dynasty": "string",
    "content": "string"
  },
  "image_url": "string (URL)",
  "generation_type": "string (enum)",
  "prompt": "string",
  "user_description": "string | null",
  "style": "string (enum)",
  "size": "string (enum)",
  "quality": "string (enum)",
  "knowledge_points": "array | null",
  "provider": "string (enum)",
  "model_name": "string | null",
  "version": "integer",
  "parent_image_id": "string (UUID) | null",
  "adjustment_instruction": "string | null",
  "regeneration_mode": "string (enum) | null",
  "refinement_type": "string (enum) | null",
  "refinement_strength": "float | null",
  "inpaint_mask_path": "string | null",
  "inpaint_coordinates": "object | null",
  "is_shared_to_class": "boolean",
  "class_id": "string (UUID) | null",
  "is_public": "boolean",
  "generation_time": "float | null",
  "view_count": "integer",
  "is_approved": "boolean",
  "created_at": "string (ISO 8601)",
  "updated_at": "string (ISO 8601) | null"
}
```

### 9.2 枚举类型

**ImageGenerationType** (生成类型):
- `teacher_teaching`: 教师教学用图
- `student_creative`: 学生创意图
- `knowledge_fusion`: 知识融合图

**ImageStyle** (艺术风格):
- `ink_wash`: 水墨画
- `gongbi`: 工笔画
- `oil_painting`: 油画
- `modern_illustration`: 现代插画
- `watercolor`: 水彩画

**ImageSize** (图像尺寸):
- `1024x1024`: 方形
- `1792x1024`: 横向
- `1024x1792`: 纵向

**ImageQuality** (图像质量):
- `standard`: 标准
- `hd`: 高清

**ServiceProvider** (服务商):
- `modelscope`: 魔搭
- `zhipu`: 智谱
- `openai`: OpenAI


**RegenerationMode** (再生成模式):
- `full`: 完全重新生成
- `refine`: 微调（保持整体风格）
- `inpaint`: 局部重绘

**RefinementType** (微调类型):
- `adjust_color`: 调整色彩
- `adjust_composition`: 调整构图
- `adjust_detail`: 调整细节
- `adjust_lighting`: 调整光影
- `adjust_atmosphere`: 调整氛围

**TaskStatus** (任务状态):
- `pending`: 等待处理
- `processing`: 处理中
- `completed`: 已完成
- `failed`: 失败

---

## 10. 错误处理

### 10.1 错误响应格式

所有错误响应都遵循统一的格式:

```json
{
  "error": {
    "code": "ERROR_CODE",
    "message": "错误描述",
    "details": "详细错误信息（可选）",
    "provider": "服务商名称（可选）",
    "retry_allowed": true
  }
}
```

### 10.2 常见错误码

| 错误码 | HTTP状态码 | 说明 | 可重试 |
|--------|-----------|------|--------|
| `API_KEY_NOT_FOUND` | 400 | 未找到有效的API密钥 | 否 |
| `INVALID_POETRY_ID` | 404 | 诗词不存在 | 否 |
| `INVALID_IMAGE_ID` | 404 | 图像不存在 | 否 |
| `PERMISSION_DENIED` | 403 | 无权限操作 | 否 |
| `IMAGE_GENERATION_FAILED` | 502 | 图像生成失败 | 是 |
| `AI_SERVICE_ERROR` | 502 | AI服务调用失败 | 是 |
| `CONTENT_MODERATION_FAILED` | 400 | 内容审核未通过 | 是 |
| `TASK_TIMEOUT` | 504 | 任务超时 | 是 |
| `RATE_LIMIT_EXCEEDED` | 429 | 超过速率限制 | 是 |
| `INVALID_PARAMETERS` | 400 | 参数验证失败 | 否 |
| `STORAGE_ERROR` | 500 | 存储错误 | 是 |

### 10.3 错误示例

**API密钥未配置**:
```json
{
  "error": {
    "code": "API_KEY_NOT_FOUND",
    "message": "未找到modelscope的有效API密钥，请先配置",
    "provider": "modelscope",
    "retry_allowed": false
  }
}
```

**权限不足**:
```json
{
  "error": {
    "code": "PERMISSION_DENIED",
    "message": "无权限删除此图像",
    "details": "只有图像创建者可以删除图像",
    "retry_allowed": false
  }
}
```

**AI服务调用失败**:
```json
{
  "error": {
    "code": "AI_SERVICE_ERROR",
    "message": "图像生成失败",
    "details": "API调用超时，请稍后重试",
    "provider": "modelscope",
    "retry_allowed": true
  }
}
```

**速率限制**:
```json
{
  "error": {
    "code": "RATE_LIMIT_EXCEEDED",
    "message": "超过速率限制",
    "details": "每小时最多生成10张图像，请稍后再试",
    "retry_allowed": true
  }
}
```


---

## 11. WebSocket实时通知

图像生成过程中，系统会通过WebSocket推送实时进度更新。

**WebSocket端点**: `ws://your-domain/ws/{user_id}`

**认证**: 连接时需要提供JWT token作为查询参数: `?token=<jwt_token>`

### 11.1 消息格式

**任务开始**:
```json
{
  "type": "image_generation_started",
  "task_id": "880e8400-e29b-41d4-a716-446655440003",
  "progress": 10
}
```

**进度更新**:
```json
{
  "type": "image_generation_progress",
  "task_id": "880e8400-e29b-41d4-a716-446655440003",
  "progress": 65,
  "message": "正在生成图像..."
}
```

**任务完成**:
```json
{
  "type": "image_generation_completed",
  "task_id": "880e8400-e29b-41d4-a716-446655440003",
  "image_id": "660e8400-e29b-41d4-a716-446655440001",
  "image_url": "https://example.com/images/poetry_image_001.jpg",
  "progress": 100
}
```

**任务失败**:
```json
{
  "type": "image_generation_failed",
  "task_id": "880e8400-e29b-41d4-a716-446655440003",
  "error": "API调用超时，请稍后重试"
}
```

---

## 12. 最佳实践

### 12.1 API密钥配置

在使用图像生成功能前，用户需要先配置AI服务商的API密钥:

1. 访问 `/api/api-keys` 端点配置密钥
2. 选择 `function_type` 为 `image_generation`
3. 激活密钥 (`is_active: true`)

### 12.2 提示词优化建议

为了获得更好的图像效果，建议:

1. **使用知识融合模式**: 选择相关的知识点标签，帮助AI更好地理解诗词
2. **提供详细描述**: 在 `user_description` 中描述你对诗词的理解和期望的画面效果
3. **选择合适的风格**: 根据诗词的朝代和意境选择匹配的艺术风格
4. **迭代优化**: 使用微调和再生成功能逐步优化图像效果

### 12.3 版本管理建议

1. **保留原始版本**: 不要删除原始生成的图像，便于后续对比
2. **记录调整指令**: 在再生成时提供清晰的 `adjustment_instruction`
3. **使用微调而非完全重生成**: 如果只需要细微调整，使用微调功能更高效

### 12.4 性能优化

1. **使用缓存**: 相同诗词和参数的生成请求会使用缓存的提示词
2. **选择合适的尺寸和质量**: 高清大尺寸图像生成时间更长
3. **监控任务状态**: 使用WebSocket实时监控，避免频繁轮询API

### 12.5 错误处理

1. **检查API密钥**: 生成前确保已配置有效的API密钥
2. **处理重试**: 对于可重试的错误（`retry_allowed: true`），实现自动重试逻辑
3. **用户友好提示**: 将错误信息转换为用户易懂的提示

---

## 13. 示例代码

### 13.1 Python示例

```python
import requests
import json

# 配置
API_BASE_URL = "https://your-domain/api"
TOKEN = "your_jwt_token"

headers = {
    "Authorization": f"Bearer {TOKEN}",
    "Content-Type": "application/json"
}

# 1. 生成图像
def generate_image(poetry_id):
    url = f"{API_BASE_URL}/poetry-images/generate"
    data = {
        "poetry_id": poetry_id,
        "generation_type": "teacher_teaching",
        "user_description": "强调月光的清冷感",
        "style": "ink_wash",
        "size": "1024x1024",
        "quality": "hd",
        "knowledge_points": ["意象:月", "情感:思乡"],
        "provider": "modelscope"
    }
    
    response = requests.post(url, headers=headers, json=data)
    return response.json()

# 2. 查询任务状态
def check_task_status(task_id):
    url = f"{API_BASE_URL}/poetry-images/tasks/{task_id}"
    response = requests.get(url, headers=headers)
    return response.json()

# 3. 获取图像列表
def get_images(poetry_id=None, page=1, page_size=20):
    url = f"{API_BASE_URL}/poetry-images"
    params = {"page": page, "page_size": page_size}
    if poetry_id:
        params["poetry_id"] = poetry_id
    
    response = requests.get(url, headers=headers, params=params)
    return response.json()

# 使用示例
if __name__ == "__main__":
    # 生成图像
    result = generate_image("550e8400-e29b-41d4-a716-446655440000")
    task_id = result["task_id"]
    print(f"任务已创建: {task_id}")
    
    # 查询状态
    import time
    while True:
        status = check_task_status(task_id)
        print(f"任务状态: {status['status']}, 进度: {status['progress']}%")
        
        if status["status"] in ["completed", "failed"]:
            break
        
        time.sleep(5)
    
    # 获取图像列表
    images = get_images()
    print(f"共有 {images['total']} 张图像")
```


### 13.2 JavaScript/TypeScript示例

```javascript
// API客户端类
class PoetryImageAPI {
  constructor(baseURL, token) {
    this.baseURL = baseURL;
    this.token = token;
  }

  async request(endpoint, options = {}) {
    const url = `${this.baseURL}${endpoint}`;
    const headers = {
      'Authorization': `Bearer ${this.token}`,
      'Content-Type': 'application/json',
      ...options.headers
    };

    const response = await fetch(url, {
      ...options,
      headers
    });

    if (!response.ok) {
      const error = await response.json();
      throw new Error(error.error.message);
    }

    return response.json();
  }

  // 生成图像
  async generateImage(params) {
    return this.request('/poetry-images/generate', {
      method: 'POST',
      body: JSON.stringify(params)
    });
  }

  // 查询任务状态
  async getTaskStatus(taskId) {
    return this.request(`/poetry-images/tasks/${taskId}`);
  }

  // 获取图像列表
  async getImages(filters = {}) {
    const params = new URLSearchParams(filters);
    return this.request(`/poetry-images?${params}`);
  }

  // 微调图像
  async refineImage(imageId, params) {
    return this.request(`/poetry-images/${imageId}/refine`, {
      method: 'POST',
      body: JSON.stringify(params)
    });
  }

  // 删除图像
  async deleteImage(imageId, deleteVersions = false) {
    return this.request(
      `/poetry-images/${imageId}?delete_versions=${deleteVersions}`,
      { method: 'DELETE' }
    );
  }
}

// 使用示例
const api = new PoetryImageAPI('https://your-domain/api', 'your_jwt_token');

// 生成图像
async function generateAndWait() {
  try {
    // 1. 创建生成任务
    const result = await api.generateImage({
      poetry_id: '550e8400-e29b-41d4-a716-446655440000',
      generation_type: 'teacher_teaching',
      user_description: '强调月光的清冷感',
      style: 'ink_wash',
      size: '1024x1024',
      quality: 'hd',
      knowledge_points: ['意象:月', '情感:思乡'],
      provider: 'modelscope'
    });

    console.log('任务已创建:', result.task_id);

    // 2. 轮询任务状态
    let status;
    do {
      await new Promise(resolve => setTimeout(resolve, 5000));
      status = await api.getTaskStatus(result.task_id);
      console.log(`进度: ${status.progress}%`);
    } while (status.status === 'pending' || status.status === 'processing');

    if (status.status === 'completed') {
      console.log('图像生成成功:', status.result_image_id);
      return status.result_image_id;
    } else {
      console.error('图像生成失败:', status.error_message);
      throw new Error(status.error_message);
    }
  } catch (error) {
    console.error('错误:', error.message);
    throw error;
  }
}

// WebSocket监听（推荐方式）
function connectWebSocket(userId, token) {
  const ws = new WebSocket(`ws://your-domain/ws/${userId}?token=${token}`);

  ws.onopen = () => {
    console.log('WebSocket连接已建立');
  };

  ws.onmessage = (event) => {
    const message = JSON.parse(event.data);
    
    switch (message.type) {
      case 'image_generation_started':
        console.log('图像生成开始:', message.task_id);
        break;
      
      case 'image_generation_progress':
        console.log(`进度: ${message.progress}% - ${message.message}`);
        break;
      
      case 'image_generation_completed':
        console.log('图像生成完成:', message.image_url);
        // 更新UI显示新图像
        break;
      
      case 'image_generation_failed':
        console.error('图像生成失败:', message.error);
        break;
    }
  };

  ws.onerror = (error) => {
    console.error('WebSocket错误:', error);
  };

  ws.onclose = () => {
    console.log('WebSocket连接已关闭');
    // 实现重连逻辑
  };

  return ws;
}
```

### 13.3 Vue.js组合式函数示例

```javascript
// composables/useImageGeneration.js
import { ref, onMounted, onUnmounted } from 'vue';
import { useUserStore } from '@/stores/user';

export function useImageGeneration() {
  const userStore = useUserStore();
  const ws = ref(null);
  const generationTasks = ref(new Map());

  // 连接WebSocket
  const connectWebSocket = () => {
    const token = userStore.token;
    const userId = userStore.user.id;
    
    ws.value = new WebSocket(
      `ws://${window.location.host}/ws/${userId}?token=${token}`
    );

    ws.value.onmessage = (event) => {
      const message = JSON.parse(event.data);
      handleWebSocketMessage(message);
    };

    ws.value.onerror = (error) => {
      console.error('WebSocket error:', error);
    };

    ws.value.onclose = () => {
      // 重连逻辑
      setTimeout(connectWebSocket, 5000);
    };
  };

  // 处理WebSocket消息
  const handleWebSocketMessage = (message) => {
    const taskId = message.task_id;
    
    if (!generationTasks.value.has(taskId)) {
      generationTasks.value.set(taskId, {
        status: 'pending',
        progress: 0
      });
    }

    const task = generationTasks.value.get(taskId);

    switch (message.type) {
      case 'image_generation_started':
        task.status = 'processing';
        task.progress = message.progress;
        break;

      case 'image_generation_progress':
        task.progress = message.progress;
        task.message = message.message;
        break;

      case 'image_generation_completed':
        task.status = 'completed';
        task.progress = 100;
        task.imageId = message.image_id;
        task.imageUrl = message.image_url;
        break;

      case 'image_generation_failed':
        task.status = 'failed';
        task.error = message.error;
        break;
    }
  };

  // 生成图像
  const generateImage = async (params) => {
    const response = await fetch('/api/poetry-images/generate', {
      method: 'POST',
      headers: {
        'Authorization': `Bearer ${userStore.token}`,
        'Content-Type': 'application/json'
      },
      body: JSON.stringify(params)
    });

    const result = await response.json();
    
    if (!response.ok) {
      throw new Error(result.error.message);
    }

    // 初始化任务状态
    generationTasks.value.set(result.task_id, {
      status: 'pending',
      progress: 0
    });

    return result.task_id;
  };

  // 获取任务状态
  const getTaskStatus = (taskId) => {
    return generationTasks.value.get(taskId);
  };

  onMounted(() => {
    connectWebSocket();
  });

  onUnmounted(() => {
    if (ws.value) {
      ws.value.close();
    }
  });

  return {
    generateImage,
    getTaskStatus,
    generationTasks
  };
}
```

---

## 14. 附录

### 14.1 速率限制

| 操作 | 限制 | 时间窗口 |
|------|------|---------|
| 图像生成 | 10次 | 每小时 |
| 图像查询 | 100次 | 每分钟 |
| 图像删除 | 20次 | 每小时 |

### 14.2 图像尺寸与成本参考

| 尺寸 | 像素 | 相对成本 | 生成时间（估计） |
|------|------|---------|----------------|
| 方形 | 1024×1024 | 1x | 30-60秒 |
| 横向 | 1792×1024 | 1.5x | 45-90秒 |
| 纵向 | 1024×1792 | 1.5x | 45-90秒 |

### 14.3 支持的知识点类型

- `意象:<值>`: 诗词中的具体意象（如"月"、"山"、"水"）
- `情感:<值>`: 诗词表达的情感（如"思乡"、"豪迈"、"悲伤"）
- `背景:<值>`: 诗词的时代背景（如"唐代"、"战乱"）
- `手法:<值>`: 艺术手法（如"比喻"、"拟人"、"对比"）

### 14.4 更新日志

**v1.0.0** (2024-01-15)
- 初始版本发布
- 支持基础图像生成功能
- 支持图像再生成和版本管理
- 支持图像微调和局部重绘
- 集成魔搭、智谱、OpenAI三个服务商

---

## 15. 联系与支持

如有问题或建议，请联系:
- 技术支持邮箱: support@example.com
- 开发者文档: https://docs.example.com
- GitHub仓库: https://github.com/example/poetry-platform

---

**文档版本**: v1.0.0  
**最后更新**: 2024-01-15  
**维护者**: 开发团队
