# 班级管理模块 API 参考文档

## 目录
- [教师端 - 班级管理](#教师端---班级管理)
- [学生端 - 班级操作](#学生端---班级操作)
- [教师端 - 学情监控](#教师端---学情监控)

---

## 教师端 - 班级管理

### 1. 创建班级

**端点**: `POST /api/v1/classes`

**权限**: 教师、管理员

**请求体**:
```json
{
  "name": "高一1班",
  "description": "2024年秋季班"
}
```

**响应**: `201 Created`
```json
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "name": "高一1班",
  "description": "2024年秋季班",
  "invite_code": "ABC123",
  "teacher_id": "550e8400-e29b-41d4-a716-446655440001",
  "created_at": "2024-01-01T00:00:00Z"
}
```

---

### 2. 查询教师班级列表

**端点**: `GET /api/v1/classes`

**权限**: 教师、管理员

**响应**: `200 OK`
```json
[
  {
    "id": "550e8400-e29b-41d4-a716-446655440000",
    "name": "高一1班",
    "description": "2024年秋季班",
    "invite_code": "ABC123",
    "teacher_id": "550e8400-e29b-41d4-a716-446655440001",
    "created_at": "2024-01-01T00:00:00Z"
  }
]
```

---

### 3. 查询班级详情

**端点**: `GET /api/v1/classes/{class_id}`

**权限**: 教师（仅自己创建的班级）、管理员

**响应**: `200 OK`
```json
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "name": "高一1班",
  "description": "2024年秋季班",
  "invite_code": "ABC123",
  "teacher_id": "550e8400-e29b-41d4-a716-446655440001",
  "created_at": "2024-01-01T00:00:00Z"
}
```

---

### 4. 查询班级学生列表

**端点**: `GET /api/v1/classes/{class_id}/students`

**权限**: 教师（仅自己创建的班级）、管理员

**响应**: `200 OK`
```json
[
  {
    "id": "550e8400-e29b-41d4-a716-446655440002",
    "username": "student1",
    "email": "student1@example.com",
    "quiz_count": 10,
    "avg_score": 85.5,
    "wrong_question_count": 5,
    "joined_at": "2024-01-01T00:00:00Z"
  }
]
```

---

### 5. 查询待审核申请

**端点**: `GET /api/v1/classes/{class_id}/pending-requests`

**权限**: 教师（仅自己创建的班级）、管理员

**响应**: `200 OK`
```json
[
  {
    "id": "550e8400-e29b-41d4-a716-446655440003",
    "class_id": "550e8400-e29b-41d4-a716-446655440000",
    "student_id": "550e8400-e29b-41d4-a716-446655440002",
    "status": "pending",
    "joined_at": "2024-01-01T00:00:00Z",
    "approved_at": null
  }
]
```

---

### 6. 审核加入申请

**端点**: `POST /api/v1/classes/{class_id}/approve-request`

**权限**: 教师（仅自己创建的班级）、管理员

**请求体**:
```json
{
  "membership_id": "550e8400-e29b-41d4-a716-446655440003",
  "approved": true
}
```

**响应**: `200 OK`
```json
{
  "message": "已批准学生加入班级"
}
```

或拒绝时：
```json
{
  "message": "已拒绝学生加入申请"
}
```

---

### 7. 移除学生

**端点**: `DELETE /api/v1/classes/{class_id}/students/{student_id}`

**权限**: 教师（仅自己创建的班级）、管理员

**响应**: `200 OK`
```json
{
  "message": "学生已从班级中移除"
}
```

---

## 学生端 - 班级操作

### 1. 加入班级

**端点**: `POST /api/v1/classes/join`

**权限**: 所有已认证用户

**请求体**:
```json
{
  "invite_code": "ABC123"
}
```

**响应**: `201 Created`
```json
{
  "id": "550e8400-e29b-41d4-a716-446655440003",
  "class_id": "550e8400-e29b-41d4-a716-446655440000",
  "student_id": "550e8400-e29b-41d4-a716-446655440002",
  "status": "pending",
  "joined_at": "2024-01-01T00:00:00Z",
  "approved_at": null
}
```

**错误响应**:
- `404 Not Found`: 邀请码无效
- `400 Bad Request`: 已在班级中或申请待审核

---

### 2. 查询已加入班级列表

**端点**: `GET /api/v1/classes/my-classes`

**权限**: 所有已认证用户

**响应**: `200 OK`
```json
[
  {
    "id": "550e8400-e29b-41d4-a716-446655440000",
    "name": "高一1班",
    "description": "2024年秋季班",
    "invite_code": "ABC123",
    "teacher_id": "550e8400-e29b-41d4-a716-446655440001",
    "created_at": "2024-01-01T00:00:00Z"
  }
]
```

---

### 3. 退出班级

**端点**: `DELETE /api/v1/classes/my-classes/{class_id}`

**权限**: 所有已认证用户

**响应**: `200 OK`
```json
{
  "message": "已退出班级"
}
```

**错误响应**:
- `404 Not Found`: 不在该班级中

---

## 教师端 - 学情监控

### 1. 查询学生详细学情

**端点**: `GET /api/v1/classes/{class_id}/students/{student_id}/performance`

**权限**: 教师（仅自己创建的班级）、管理员

**查询参数**:
- `poetry_id` (可选): 按诗词ID筛选
- `question_type` (可选): 按题型筛选 (choice, fill_blank, short_answer)
- `start_date` (可选): 开始日期 (ISO 8601格式)
- `end_date` (可选): 结束日期 (ISO 8601格式)

**示例**: 
```
GET /api/v1/classes/{class_id}/students/{student_id}/performance?poetry_id=550e8400-e29b-41d4-a716-446655440010&start_date=2024-01-01T00:00:00Z
```

**响应**: `200 OK`
```json
{
  "student": {
    "id": "550e8400-e29b-41d4-a716-446655440002",
    "username": "student1",
    "email": "student1@example.com"
  },
  "quiz_records": [
    {
      "quiz_id": "550e8400-e29b-41d4-a716-446655440020",
      "poetry_title": "静夜思",
      "poetry_author": "李白",
      "score": 85.0,
      "total_questions": 10,
      "correct_count": 8,
      "completed_at": "2024-01-01T10:00:00Z"
    }
  ],
  "wrong_questions": [
    {
      "id": "550e8400-e29b-41d4-a716-446655440030",
      "question_id": "550e8400-e29b-41d4-a716-446655440031",
      "question_text": "诗中表达了作者怎样的情感？",
      "question_type": "short_answer",
      "poetry_title": "静夜思",
      "wrong_answer": "思念家乡",
      "correct_answer": "思念故乡，表达了游子的孤独和对家乡的深切思念",
      "ai_explanation": "您的答案基本正确，但可以更详细地描述...",
      "wrong_count": 1,
      "last_wrong_at": "2024-01-01T10:00:00Z"
    }
  ],
  "statistics": {
    "total_quizzes": 10,
    "average_score": 85.5,
    "total_wrong_questions": 5
  }
}
```

---

### 2. 查询班级整体统计

**端点**: `GET /api/v1/classes/{class_id}/statistics`

**权限**: 教师（仅自己创建的班级）、管理员

**查询参数**:
- `poetry_id` (可选): 按诗词ID筛选
- `start_date` (可选): 开始日期 (ISO 8601格式)
- `end_date` (可选): 结束日期 (ISO 8601格式)

**示例**: 
```
GET /api/v1/classes/{class_id}/statistics?start_date=2024-01-01T00:00:00Z&end_date=2024-01-31T23:59:59Z
```

**响应**: `200 OK`
```json
{
  "class_id": "550e8400-e29b-41d4-a716-446655440000",
  "class_name": "高一1班",
  "student_count": 30,
  "statistics": {
    "total_quizzes": 300,
    "average_score": 82.5,
    "average_correct_rate": 78.3,
    "total_questions_answered": 3000,
    "total_correct_answers": 2349
  }
}
```

---

## 通用错误响应

### 401 Unauthorized
```json
{
  "detail": "无法验证凭证"
}
```

### 403 Forbidden
```json
{
  "detail": "权限不足"
}
```

或
```json
{
  "detail": "无权访问此资源"
}
```

### 404 Not Found
```json
{
  "detail": "班级不存在"
}
```

### 500 Internal Server Error
```json
{
  "error": {
    "code": "9001",
    "message": "服务器内部错误",
    "details": null
  },
  "request_id": "550e8400-e29b-41d4-a716-446655440099"
}
```

---

## 认证

所有API端点都需要JWT认证。在请求头中包含：

```
Authorization: Bearer {your_jwt_token}
```

获取JWT令牌：
```bash
POST /api/v1/auth/login
Content-Type: application/json

{
  "username": "your_username",
  "password": "your_password"
}
```

---

## 数据模型

### 班级状态
- 班级创建后立即可用
- 邀请码永久有效（除非班级被删除）

### 成员关系状态
- `pending`: 待审核
- `approved`: 已批准
- `rejected`: 已拒绝

### 学情数据
- 实时计算，无缓存
- 支持多维度筛选
- 统计数据精确到小数点后2位

---

## 使用流程

### 教师创建班级并管理学生
1. 教师创建班级 → 获得邀请码
2. 学生使用邀请码申请加入
3. 教师查看待审核申请
4. 教师批准/拒绝申请
5. 教师查看班级学生列表
6. 教师查看学生学情

### 学生加入班级
1. 学生获取班级邀请码
2. 学生申请加入班级
3. 等待教师审核
4. 审核通过后可以查看已加入的班级

### 学情监控
1. 教师查看班级整体统计
2. 教师查看特定学生的详细学情
3. 使用筛选条件精确分析
4. 根据数据调整教学策略

---

## 注意事项

1. **邀请码唯一性**: 每个班级的邀请码都是唯一的，长度为6位
2. **数据隔离**: 教师只能管理自己创建的班级
3. **权限控制**: 学生只能查看已加入的班级
4. **重复申请**: 被拒绝的学生可以重新申请加入
5. **统计实时性**: 学情数据实时计算，可能影响性能（大班级建议使用筛选）

---

## 测试建议

使用Swagger UI进行API测试：
- 开发环境: http://localhost:8000/docs
- 生产环境: https://your-domain.com/docs

或使用curl/Postman等工具进行测试。
