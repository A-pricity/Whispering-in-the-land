# API文档

## 概述

本文档描述诗词里的山河古诗文AI教辅备课平台的RESTful API接口。

### 基础信息

- **Base URL**: `http://localhost:8000/api/v1`
- **认证方式**: JWT Bearer Token
- **内容类型**: `application/json`
- **字符编码**: UTF-8

### 自动生成文档

平台使用FastAPI自动生成交互式API文档：

- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc
- **OpenAPI JSON**: http://localhost:8000/openapi.json

### 通用响应格式

**成功响应**
```json
{
  "data": { ... },
  "message": "操作成功"
}
```

**错误响应**
```json
{
  "error": {
    "code": "ERROR_CODE",
    "message": "错误描述",
    "details": { ... }
  }
}
```

### HTTP状态码

| 状态码 | 说明 |
|--------|------|
| 200 | 请求成功 |
| 201 | 创建成功 |
| 204 | 删除成功（无内容） |
| 400 | 请求参数错误 |
| 401 | 未认证 |
| 403 | 无权限 |
| 404 | 资源不存在 |
| 413 | 请求体过大 |
| 429 | 请求过于频繁 |
| 500 | 服务器错误 |

---

## 认证接口

### 用户注册

**端点**: `POST /auth/register`

**请求体**
```json
{
  "username": "string",
  "email": "string",
  "password": "string",
  "role": "teacher|student"
}
```

**响应** (201)
```json
{
  "id": "uuid",
  "username": "string",
  "email": "string",
  "role": "string",
  "created_at": "datetime"
}
```

### 用户登录

**端点**: `POST /auth/login`

**请求体** (form-data)
```
username: string
password: string
```

**响应** (200)
```json
{
  "access_token": "string",
  "token_type": "bearer",
  "user": {
    "id": "uuid",
    "username": "string",
    "role": "string"
  }
}
```

### 获取当前用户

**端点**: `GET /auth/me`

**Headers**
```
Authorization: Bearer <token>
```

**响应** (200)
```json
{
  "id": "uuid",
  "username": "string",
  "email": "string",
  "role": "string",
  "avatar_url": "string"
}
```

---

## 用户管理接口

### 更新个人信息

**端点**: `PUT /users/me`

**Headers**
```
Authorization: Bearer <token>
```

**请求体**
```json
{
  "email": "string",
  "avatar_url": "string"
}
```

**响应** (200)
```json
{
  "id": "uuid",
  "username": "string",
  "email": "string",
  "avatar_url": "string"
}
```

### 修改密码

**端点**: `PUT /users/me/password`

**Headers**
```
Authorization: Bearer <token>
```

**请求体**
```json
{
  "old_password": "string",
  "new_password": "string"
}
```

**响应** (200)
```json
{
  "message": "密码修改成功"
}
```

---

## API密钥管理接口

### 添加API密钥

**端点**: `POST /api-keys`

**Headers**
```
Authorization: Bearer <token>
```

**请求体**
```json
{
  "provider": "modelscope|zhipu|openai",
  "function_type": "text_generation|image_generation",
  "api_key": "string",
  "name": "string"
}
```

**响应** (201)
```json
{
  "id": "uuid",
  "provider": "string",
  "function_type": "string",
  "masked_key": "sk-***abc",
  "name": "string",
  "is_active": false,
  "created_at": "datetime"
}
```

### 获取API密钥列表

**端点**: `GET /api-keys`

**Headers**
```
Authorization: Bearer <token>
```

**响应** (200)
```json
{
  "keys": [
    {
      "id": "uuid",
      "provider": "string",
      "function_type": "string",
      "masked_key": "string",
      "name": "string",
      "is_active": boolean,
      "created_at": "datetime"
    }
  ]
}
```

### 激活API密钥

**端点**: `PUT /api-keys/{key_id}/activate`

**Headers**
```
Authorization: Bearer <token>
```

**响应** (200)
```json
{
  "id": "uuid",
  "is_active": true
}
```

### 删除API密钥

**端点**: `DELETE /api-keys/{key_id}`

**Headers**
```
Authorization: Bearer <token>
```

**响应** (204)

---

## 班级管理接口

### 创建班级（教师）

**端点**: `POST /classes`

**Headers**
```
Authorization: Bearer <token>
```

**请求体**
```json
{
  "name": "string",
  "description": "string"
}
```

**响应** (201)
```json
{
  "id": "uuid",
  "name": "string",
  "description": "string",
  "invite_code": "string",
  "teacher_id": "uuid",
  "created_at": "datetime"
}
```

### 获取班级列表（教师）

**端点**: `GET /classes`

**Headers**
```
Authorization: Bearer <token>
```

**查询参数**
- `page`: 页码（默认1）
- `limit`: 每页数量（默认20）

**响应** (200)
```json
{
  "items": [
    {
      "id": "uuid",
      "name": "string",
      "description": "string",
      "invite_code": "string",
      "student_count": integer,
      "created_at": "datetime"
    }
  ],
  "total": integer,
  "page": integer,
  "pages": integer
}
```

### 获取班级详情

**端点**: `GET /classes/{class_id}`

**Headers**
```
Authorization: Bearer <token>
```

**响应** (200)
```json
{
  "id": "uuid",
  "name": "string",
  "description": "string",
  "invite_code": "string",
  "teacher": {
    "id": "uuid",
    "username": "string"
  },
  "students": [
    {
      "id": "uuid",
      "username": "string",
      "joined_at": "datetime",
      "quiz_count": integer,
      "avg_score": float
    }
  ]
}
```

### 加入班级（学生）

**端点**: `POST /classes/join`

**Headers**
```
Authorization: Bearer <token>
```

**请求体**
```json
{
  "invite_code": "string"
}
```

**响应** (201)
```json
{
  "class_id": "uuid",
  "status": "pending",
  "message": "申请已提交，等待教师审核"
}
```

### 审核加入申请（教师）

**端点**: `PUT /classes/{class_id}/memberships/{membership_id}`

**Headers**
```
Authorization: Bearer <token>
```

**请求体**
```json
{
  "status": "approved|rejected"
}
```

**响应** (200)
```json
{
  "id": "uuid",
  "status": "approved",
  "message": "已批准学生加入"
}
```

### 移除学生（教师）

**端点**: `DELETE /classes/{class_id}/students/{student_id}`

**Headers**
```
Authorization: Bearer <token>
```

**响应** (204)

---

## 诗词管理接口

### 创建诗词

**端点**: `POST /poetry`

**Headers**
```
Authorization: Bearer <token>
```

**请求体**
```json
{
  "title": "string",
  "author": "string",
  "dynasty": "string",
  "content": "string",
  "grade_level": "primary|middle|high",
  "textbook_version": "string"
}
```

**响应** (201)
```json
{
  "id": "uuid",
  "title": "string",
  "author": "string",
  "dynasty": "string",
  "content": "string",
  "grade_level": "string",
  "textbook_version": "string",
  "created_at": "datetime"
}
```

### 获取诗词列表

**端点**: `GET /poetry`

**Headers**
```
Authorization: Bearer <token>
```

**查询参数**
- `page`: 页码
- `limit`: 每页数量
- `search`: 搜索关键词（标题、作者）
- `grade_level`: 学段筛选
- `textbook_version`: 教材版本筛选

**响应** (200)
```json
{
  "items": [
    {
      "id": "uuid",
      "title": "string",
      "author": "string",
      "dynasty": "string",
      "grade_level": "string",
      "created_at": "datetime"
    }
  ],
  "total": integer,
  "page": integer,
  "pages": integer
}
```

### 获取诗词详情

**端点**: `GET /poetry/{poetry_id}`

**Headers**
```
Authorization: Bearer <token>
```

**响应** (200)
```json
{
  "id": "uuid",
  "title": "string",
  "author": "string",
  "dynasty": "string",
  "content": "string",
  "grade_level": "string",
  "textbook_version": "string",
  "teaching_materials": [...],
  "exercises": [...],
  "created_at": "datetime"
}
```

### 更新诗词

**端点**: `PUT /poetry/{poetry_id}`

**Headers**
```
Authorization: Bearer <token>
```

**请求体**
```json
{
  "title": "string",
  "author": "string",
  "content": "string"
}
```

**响应** (200)

### 删除诗词

**端点**: `DELETE /poetry/{poetry_id}`

**Headers**
```
Authorization: Bearer <token>
```

**响应** (204)

---

## AI内容生成接口

### 生成教学材料

**端点**: `POST /teaching-materials`

**Headers**
```
Authorization: Bearer <token>
```

**请求体**
```json
{
  "poetry_id": "uuid",
  "material_type": "appreciation|imagery_analysis|background|techniques|theme"
}
```

**响应** (202)
```json
{
  "task_id": "string",
  "status": "pending",
  "message": "任务已创建，正在处理"
}
```

### 生成练习题

**端点**: `POST /exercises`

**Headers**
```
Authorization: Bearer <token>
```

**请求体**
```json
{
  "poetry_id": "uuid",
  "question_types": ["choice", "fill_blank", "short_answer"],
  "count": integer
}
```

**响应** (202)
```json
{
  "task_id": "string",
  "status": "pending"
}
```

### 生成课程设计（AI）

**端点**: `POST /course-designs`

**Headers**
```
Authorization: Bearer <token>
```

**请求体**
```json
{
  "theme": "string",
  "grade_level": "string",
  "class_hours": integer,
  "objectives": "string",
  "key_points": "string",
  "custom_requirements": "string"
}
```

**响应** (202)
```json
{
  "task_id": "string",
  "status": "pending"
}
```

### 查询任务状态

**端点**: `GET /tasks/{task_id}`

**Headers**
```
Authorization: Bearer <token>
```

**响应** (200)
```json
{
  "task_id": "string",
  "status": "pending|processing|completed|failed",
  "progress": integer,
  "result": { ... },
  "error": "string"
}
```

---

## 课程设计管理接口

### 获取课程设计列表

**端点**: `GET /course-designs`

**Headers**
```
Authorization: Bearer <token>
```

**查询参数**
- `page`: 页码（默认1）
- `limit`: 每页数量（默认12）
- `search`: 搜索关键词（按主题搜索）
- `grade`: 年级筛选（如"高一"）
- `sort`: 排序字段（created_at|theme，默认created_at）
- `order`: 排序方向（asc|desc，默认desc）

**响应** (200)
```json
{
  "items": [
    {
      "id": "uuid",
      "theme": "string",
      "grade_level": "string",
      "class_hours": integer,
      "objectives": "string",
      "key_points": "string",
      "created_at": "datetime",
      "updated_at": "datetime"
    }
  ],
  "total": integer,
  "page": integer,
  "pages": integer,
  "limit": integer
}
```

### 获取课程设计详情

**端点**: `GET /course-designs/{course_design_id}`

**Headers**
```
Authorization: Bearer <token>
```

**响应** (200)
```json
{
  "id": "uuid",
  "user_id": "uuid",
  "theme": "string",
  "grade_level": "string",
  "class_hours": integer,
  "objectives": "string",
  "key_points": "string",
  "custom_requirements": "string",
  "content": "string",
  "created_at": "datetime",
  "updated_at": "datetime"
}
```

### 手动创建课程设计

**端点**: `POST /course-designs/manual`

**Headers**
```
Authorization: Bearer <token>
```

**请求体**
```json
{
  "theme": "string",
  "grade_level": "string",
  "class_hours": integer,
  "objectives": "string",
  "key_points": "string",
  "content": "string"
}
```

**字段说明**
- `theme`: 课程主题（必填）
- `grade_level`: 适用年级（必填）
- `class_hours`: 课时数（可选，默认2）
- `objectives`: 教学目标（可选）
- `key_points`: 教学重点（可选）
- `content`: 课程内容，Markdown格式（必填）

**响应** (201)
```json
{
  "id": "uuid",
  "theme": "string",
  "grade_level": "string",
  "class_hours": integer,
  "objectives": "string",
  "key_points": "string",
  "content": "string",
  "created_at": "datetime",
  "updated_at": "datetime"
}
```

### 更新课程设计

**端点**: `PUT /course-designs/{course_design_id}`

**Headers**
```
Authorization: Bearer <token>
```

**请求体**
```json
{
  "theme": "string",
  "grade_level": "string",
  "class_hours": integer,
  "objectives": "string",
  "key_points": "string",
  "content": "string"
}
```

**说明**
- 支持部分更新，只传需要修改的字段
- `updated_at`字段自动更新

**响应** (200)
```json
{
  "id": "uuid",
  "theme": "string",
  "grade_level": "string",
  "class_hours": integer,
  "objectives": "string",
  "key_points": "string",
  "content": "string",
  "created_at": "datetime",
  "updated_at": "datetime"
}
```

### 删除课程设计

**端点**: `DELETE /course-designs/{course_design_id}`

**Headers**
```
Authorization: Bearer <token>
```

**响应** (204)

**说明**
- 只能删除自己创建的课程设计
- 删除操作不可恢复

---

## 测验接口

### 创建测验（增强版）

**端点**: `POST /api/v1/quizzes`

**Headers**
```
Authorization: Bearer <token>
```

**请求体**
```json
{
  "quiz_type": "single|comprehensive",
  "poetry_ids": ["uuid"],
  "title": "string",
  "description": "string",
  "time_limit": integer,
  "total_score": integer,
  "pass_score": integer,
  "class_id": "uuid",
  "start_time": "datetime",
  "end_time": "datetime",
  "questions": [
    {
      "question_type": "choice|fill_blank|short_answer",
      "content": "string",
      "options": {"A": "string", "B": "string", "C": "string", "D": "string"},
      "correct_answer": "string",
      "score": integer,
      "difficulty": "easy|medium|hard",
      "explanation": "string",
      "poetry_id": "uuid",
      "source_exercise_id": integer,
      "order": integer
    }
  ]
}
```

**字段说明**
- `quiz_type`: 测验类型（single=单首诗词测验，comprehensive=综合测验）
- `poetry_ids`: 关联的诗词ID列表（单首测验传1个，综合测验传多个）
- `title`: 测验标题
- `description`: 测验描述
- `time_limit`: 时长限制（分钟）
- `total_score`: 总分
- `pass_score`: 及格分
- `questions`: 题目列表
  - `poetry_id`: 题目关联的诗词ID
  - `source_exercise_id`: 如果从练习题库选择，记录来源练习题ID
  - `order`: 题目顺序

**响应** (201)
```json
{
  "id": "uuid",
  "quiz_type": "single",
  "title": "string",
  "description": "string",
  "time_limit": 60,
  "total_score": 100,
  "pass_score": 60,
  "poetries": [
    {
      "id": "uuid",
      "title": "string",
      "author": "string"
    }
  ],
  "questions": [
    {
      "id": "uuid",
      "question_type": "choice",
      "content": "string",
      "options": {...},
      "score": 10,
      "difficulty": "medium",
      "poetry_id": "uuid",
      "order": 0
    }
  ],
  "created_at": "datetime"
}
```

### 获取测验详情（增强版）

**端点**: `GET /api/v1/quizzes/{quiz_id}`

**Headers**
```
Authorization: Bearer <token>
```

**响应** (200)
```json
{
  "id": "uuid",
  "quiz_type": "comprehensive",
  "title": "string",
  "description": "string",
  "time_limit": 60,
  "total_score": 100,
  "pass_score": 60,
  "poetries": [
    {
      "id": "uuid",
      "title": "静夜思",
      "author": "李白",
      "dynasty": "唐"
    }
  ],
  "questions": [
    {
      "id": "uuid",
      "question_type": "choice",
      "content": "《静夜思》的作者是谁？",
      "options": {
        "A": "李白",
        "B": "杜甫",
        "C": "白居易",
        "D": "王维"
      },
      "correct_answer": "A",
      "score": 5,
      "difficulty": "easy",
      "explanation": "李白是唐代著名诗人",
      "poetry_id": "uuid",
      "source_exercise_id": 123,
      "order": 0
    }
  ],
  "class_id": "uuid",
  "start_time": "datetime",
  "end_time": "datetime",
  "is_published": true,
  "created_at": "datetime",
  "updated_at": "datetime"
}
```

### 练习题查询接口（新增）

**端点**: `GET /api/v1/exercises`

**Headers**
```
Authorization: Bearer <token>
```

**查询参数**
- `poetry_ids`: 诗词ID列表，逗号分隔（如：uuid1,uuid2,uuid3）
- `question_type`: 题型筛选（choice|fill_blank|short_answer）
- `difficulty`: 难度筛选（easy|medium|hard）
- `page`: 页码（默认1）
- `limit`: 每页数量（默认20）

**响应** (200)
```json
{
  "items": [
    {
      "id": integer,
      "poetry_id": "uuid",
      "poetry_title": "静夜思",
      "poetry_author": "李白",
      "question_type": "choice",
      "content": "《静夜思》的作者是谁？",
      "options": {
        "A": "李白",
        "B": "杜甫",
        "C": "白居易",
        "D": "王维"
      },
      "correct_answer": "A",
      "score": 5,
      "difficulty": "easy",
      "explanation": "李白是唐代著名诗人",
      "created_at": "datetime"
    }
  ],
  "total": 50,
  "page": 1,
  "pages": 3,
  "limit": 20
}
```

### AI批量生成练习题（新增）

**端点**: `POST /api/v1/exercises/generate-batch`

**Headers**
```
Authorization: Bearer <token>
```

**请求体**
```json
{
  "poetry_ids": ["uuid1", "uuid2"],
  "question_config": {
    "choice_count": 5,
    "fill_blank_count": 3,
    "short_answer_count": 2,
    "difficulty": "medium",
    "custom_requirements": "重点考察诗歌意境和情感"
  }
}
```

**字段说明**
- `poetry_ids`: 要生成练习题的诗词ID列表
- `question_config`: 生成配置
  - `choice_count`: 选择题数量
  - `fill_blank_count`: 填空题数量
  - `short_answer_count`: 简答题数量
  - `difficulty`: 难度级别
  - `custom_requirements`: 自定义生成要求

**响应** (202)
```json
{
  "task_id": "string",
  "status": "pending",
  "message": "批量生成任务已创建，请通过WebSocket监听进度"
}
```

**WebSocket进度推送**
```json
{
  "type": "exercise_generation_progress",
  "task_id": "string",
  "progress": 50,
  "current_poetry": "静夜思",
  "completed_count": 5,
  "total_count": 10
}
```

**WebSocket完成通知**
```json
{
  "type": "exercise_generation_completed",
  "task_id": "string",
  "result": {
    "questions": [
      {
        "poetry_id": "uuid",
        "question_type": "choice",
        "content": "string",
        "options": {...},
        "correct_answer": "string",
        "score": 5,
        "difficulty": "medium",
        "explanation": "string"
      }
    ],
    "total_generated": 10
  }
}
```

### 测验导入模板下载（新增）

**端点**: `GET /api/v1/quizzes/template`

**Headers**
```
Authorization: Bearer <token>
```

**响应** (200)
- Content-Type: `application/vnd.openxmlformats-officedocument.spreadsheetml.sheet`
- Content-Disposition: `attachment; filename="quiz_import_template.xlsx"`

**模板格式**

Excel文件包含以下列：
| 列名 | 说明 | 必填 | 示例 |
|------|------|------|------|
| 题型 | 题目类型 | 是 | 选择题/填空题/简答题 |
| 题目内容 | 题目描述 | 是 | 《静夜思》的作者是谁？ |
| 选项A | 选择题选项A | 选择题必填 | 李白 |
| 选项B | 选择题选项B | 选择题必填 | 杜甫 |
| 选项C | 选择题选项C | 否 | 白居易 |
| 选项D | 选择题选项D | 否 | 王维 |
| 正确答案 | 正确答案 | 是 | A（选择题）或答案文本 |
| 分值 | 题目分值 | 是 | 5 |
| 难度 | 难度级别 | 否 | 简单/中等/困难 |
| 解析 | 答案解析 | 否 | 李白是唐代著名诗人 |

### 批量导入测验题目（新增）

**端点**: `POST /api/v1/quizzes/import`

**Headers**
```
Authorization: Bearer <token>
Content-Type: multipart/form-data
```

**请求体**
```
file: File (Excel或CSV文件)
poetry_id: uuid (可选，指定题目关联的诗词)
```

**响应** (200)
```json
{
  "success": 8,
  "failed": 2,
  "errors": [
    {
      "row": 5,
      "field": "题型",
      "message": "题型必须是：选择题、填空题或简答题"
    },
    {
      "row": 7,
      "field": "正确答案",
      "message": "正确答案A对应的选项不存在"
    }
  ],
  "questions": [
    {
      "question_type": "choice",
      "content": "《静夜思》的作者是谁？",
      "options": {
        "A": "李白",
        "B": "杜甫",
        "C": "白居易",
        "D": "王维"
      },
      "correct_answer": "A",
      "score": 5,
      "difficulty": "easy",
      "explanation": "李白是唐代著名诗人"
    }
  ]
}
```

**错误码说明**
- 文件格式错误：返回400，message包含具体错误
- 文件过大（>10MB）：返回413
- 解析失败：返回400，errors数组包含详细错误信息

### 提交答案

**端点**: `POST /api/v1/quizzes/{quiz_id}/submit`

**Headers**
```
Authorization: Bearer <token>
```

**请求体**
```json
{
  "answers": [
    {
      "question_id": "uuid",
      "answer": "string"
    }
  ]
}
```

**响应** (200)
```json
{
  "score": float,
  "total_questions": integer,
  "correct_count": integer,
  "results": [
    {
      "question_id": "uuid",
      "is_correct": boolean,
      "explanation": "string"
    }
  ],
  "encouragement": {
    "text": "string",
    "image_url": "string"
  }
}
```

### 获取答题历史

**端点**: `GET /quiz-records`

**Headers**
```
Authorization: Bearer <token>
```

**查询参数**
- `page`: 页码
- `limit`: 每页数量
- `poetry_id`: 诗词ID筛选

**响应** (200)
```json
{
  "items": [
    {
      "id": "uuid",
      "quiz_id": "uuid",
      "poetry_title": "string",
      "score": float,
      "completed_at": "datetime"
    }
  ],
  "total": integer
}
```

---

## 错题本接口

### 获取错题列表

**端点**: `GET /wrong-questions`

**Headers**
```
Authorization: Bearer <token>
```

**查询参数**
- `page`: 页码
- `limit`: 每页数量
- `poetry_id`: 诗词ID筛选
- `question_type`: 题型筛选
- `is_mastered`: 是否已掌握

**响应** (200)
```json
{
  "items": [
    {
      "id": "uuid",
      "question": {
        "id": "uuid",
        "question_text": "string",
        "question_type": "string"
      },
      "wrong_answer": "string",
      "correct_answer": "string",
      "ai_explanation": "string",
      "wrong_count": integer,
      "is_mastered": boolean,
      "created_at": "datetime"
    }
  ],
  "total": integer
}
```

### 标记为已掌握

**端点**: `PUT /wrong-questions/{wrong_question_id}/master`

**Headers**
```
Authorization: Bearer <token>
```

**响应** (200)
```json
{
  "id": "uuid",
  "is_mastered": true
}
```

---

## 成就系统接口

### 获取成就列表

**端点**: `GET /achievements`

**Headers**
```
Authorization: Bearer <token>
```

**查询参数**
- `include_locked`: 是否包含未解锁成就（默认true）

**响应** (200)
```json
[
  {
    "id": "uuid",
    "name": "初出茅庐",
    "description": "完成第一次测验",
    "icon_url": "string",
    "points": 10,
    "is_unlocked": true,
    "unlocked_at": "2024-01-01T12:00:00Z",
    "progress": 100,
    "current_value": 1,
    "target_value": 1
  },
  {
    "id": "uuid",
    "name": "勤学苦练",
    "description": "完成10次测验",
    "icon_url": "string",
    "points": 50,
    "is_unlocked": false,
    "unlocked_at": null,
    "progress": 50,
    "current_value": 5,
    "target_value": 10
  }
]
```

### 获取成就统计

**端点**: `GET /achievements/stats`

**Headers**
```
Authorization: Bearer <token>
```

**响应** (200)
```json
{
  "total_achievements": 14,
  "unlocked_count": 5,
  "locked_count": 9,
  "total_points": 150,
  "completion_rate": 35.71,
  "in_progress_count": 3
}
```

### 获取成就进度详情

**端点**: `GET /achievements/progress/{achievement_id}`

**Headers**
```
Authorization: Bearer <token>
```

**响应** (200)
```json
{
  "achievement_id": "uuid",
  "achievement_name": "勤学苦练",
  "progress": 50,
  "current_value": 5,
  "target_value": 10,
  "is_unlocked": false
}
```

### 按类别获取成就

**端点**: `GET /achievements/by-category`

**Headers**
```
Authorization: Bearer <token>
```

**响应** (200)
```json
{
  "learning": [
    {
      "id": "uuid",
      "name": "初出茅庐",
      "description": "完成第一次测验",
      "icon_url": "string",
      "points": 10,
      "is_unlocked": true,
      "progress": 100
    }
  ],
  "teaching": [
    {
      "id": "uuid",
      "name": "教学新手",
      "description": "生成第一份教学材料",
      "icon_url": "string",
      "points": 10,
      "is_unlocked": false,
      "progress": 0
    }
  ],
  "poetry": [
    {
      "id": "uuid",
      "name": "诗词收藏家",
      "description": "添加10首诗词",
      "icon_url": "string",
      "points": 50,
      "is_unlocked": false,
      "progress": 30
    }
  ]
}
```

### 获取已解锁成就

**端点**: `GET /achievements/unlocked`

**Headers**
```
Authorization: Bearer <token>
```

**响应** (200)
```json
[
  {
    "id": "uuid",
    "name": "初出茅庐",
    "description": "完成第一次测验",
    "icon_url": "string",
    "points": 10,
    "unlocked_at": "2024-01-01T12:00:00Z"
  }
]
```

### 管理员 - 追溯解锁所有用户

**端点**: `POST /achievements/admin/retroactive-unlock`

**Headers**
```
Authorization: Bearer <admin_token>
```

**响应** (200)
```json
{
  "total_users": 50,
  "processed_users": 50,
  "total_unlocked": 125,
  "details": [
    {
      "user_id": "uuid",
      "username": "teacher1",
      "unlocked_count": 3,
      "unlocked_achievements": ["初出茅庐", "教学新手", "诗词收藏家"]
    }
  ]
}
```

### 管理员 - 追溯解锁特定用户

**端点**: `POST /achievements/admin/retroactive-unlock/{user_id}`

**Headers**
```
Authorization: Bearer <admin_token>
```

**响应** (200)
```json
{
  "user_id": "uuid",
  "checked_count": 14,
  "unlocked_count": 3,
  "unlocked_achievements": ["初出茅庐", "教学新手", "诗词收藏家"]
}
```

### 管理员 - 解锁特定成就

**端点**: `POST /achievements/admin/unlock-achievement/{achievement_id}`

**Headers**
```
Authorization: Bearer <admin_token>
```

**响应** (200)
```json
{
  "achievement_id": "uuid",
  "achievement_name": "课程设计新手",
  "unlocked_count": 15,
  "user_ids": ["uuid1", "uuid2", "uuid3"]
}
```

### 管理员 - 健康检查

**端点**: `GET /achievements/admin/health-check`

**Headers**
```
Authorization: Bearer <admin_token>
```

**响应** (200)
```json
{
  "status": "healthy",
  "total_achievements": 14,
  "total_users": 50,
  "total_unlocked": 250,
  "average_completion_rate": 42.5,
  "recent_unlocks": 15
}
```

---

## WebSocket接口

### 连接WebSocket

**端点**: `ws://localhost:8000/ws/{user_id}`

**认证**: 通过查询参数传递token
```
ws://localhost:8000/ws/{user_id}?token=<jwt_token>
```

**消息格式**

**客户端发送（心跳）**
```json
"ping"
```

**服务器响应（心跳）**
```json
"pong"
```

**服务器推送（任务更新）**
```json
{
  "type": "task_update",
  "task_id": "string",
  "status": "processing|completed|failed",
  "progress": integer,
  "result": { ... }
}
```

**服务器推送（成就解锁）**
```json
{
  "type": "achievement_unlocked",
  "achievement_id": "uuid",
  "achievement_name": "初出茅庐",
  "achievement_description": "完成第一次测验",
  "achievement_icon_url": "string",
  "points": 10,
  "unlocked_at": "2024-01-01T12:00:00Z"
}
```

**服务器推送（成就进度更新）**
```json
{
  "type": "achievement_progress",
  "achievement_id": "uuid",
  "achievement_name": "勤学苦练",
  "progress": 50,
  "current_value": 5,
  "target_value": 10
}
```

---

## 速率限制

为防止滥用，API实施了速率限制：

| 端点类型 | 限制 |
|---------|------|
| 登录/注册 | 5次/分钟 |
| AI生成 | 10次/分钟 |
| 一般API | 100次/分钟 |

超出限制将返回429状态码。

---

## 错误码

| 错误码 | 说明 |
|--------|------|
| VALIDATION_ERROR | 请求参数验证失败 |
| AUTHENTICATION_FAILED | 认证失败 |
| PERMISSION_DENIED | 权限不足 |
| RESOURCE_NOT_FOUND | 资源不存在 |
| DUPLICATE_RESOURCE | 资源已存在 |
| AI_SERVICE_ERROR | AI服务调用失败 |
| DATABASE_ERROR | 数据库错误 |
| INTERNAL_ERROR | 服务器内部错误 |

---

## 示例代码

### Python示例

```python
import requests

# 登录
response = requests.post(
    "http://localhost:8000/api/v1/auth/login",
    data={
        "username": "teacher1",
        "password": "password123"
    }
)
token = response.json()["access_token"]

# 使用token访问API
headers = {"Authorization": f"Bearer {token}"}
response = requests.get(
    "http://localhost:8000/api/v1/poetry",
    headers=headers
)
poetry_list = response.json()
```

### JavaScript示例

```javascript
// 登录
const loginResponse = await fetch('http://localhost:8000/api/v1/auth/login', {
  method: 'POST',
  headers: {
    'Content-Type': 'application/x-www-form-urlencoded',
  },
  body: new URLSearchParams({
    username: 'teacher1',
    password: 'password123'
  })
});
const { access_token } = await loginResponse.json();

// 使用token访问API
const response = await fetch('http://localhost:8000/api/v1/poetry', {
  headers: {
    'Authorization': `Bearer ${access_token}`
  }
});
const poetryList = await response.json();
```

---

**更多详细信息请访问交互式API文档：http://localhost:8000/docs**
