# 后台管理模块使用指南

本文档介绍管理员后台管理模块的功能和使用方法。

## 概述

后台管理模块提供了三大核心功能：
1. **用户管理** - 管理系统中的所有用户
2. **成就管理** - 定义和管理系统成就
3. **基础数据管理** - 管理学段和教材版本等基础数据

所有管理员接口都需要管理员权限（`role=admin`）才能访问。

## 1. 用户管理

### 1.1 获取用户列表

**接口**: `GET /api/v1/admin/users`

**参数**:
- `role` (可选): 按角色筛选 (admin/teacher/student)
- `page` (可选): 页码，默认1
- `page_size` (可选): 每页记录数，默认20，最大100
- `search` (可选): 搜索用户名或邮箱

**示例**:
```bash
# 获取所有用户（第1页）
curl -X GET "http://localhost:8000/api/v1/admin/users" \
  -H "Authorization: Bearer YOUR_ADMIN_TOKEN"

# 筛选教师用户
curl -X GET "http://localhost:8000/api/v1/admin/users?role=teacher" \
  -H "Authorization: Bearer YOUR_ADMIN_TOKEN"

# 搜索用户
curl -X GET "http://localhost:8000/api/v1/admin/users?search=zhang" \
  -H "Authorization: Bearer YOUR_ADMIN_TOKEN"
```

**响应**:
```json
{
  "items": [
    {
      "id": "uuid",
      "username": "teacher1",
      "email": "teacher1@example.com",
      "role": "teacher",
      "avatar_url": null,
      "created_at": "2024-01-01T00:00:00Z"
    }
  ],
  "total": 100,
  "page": 1,
  "page_size": 20,
  "pages": 5
}
```

### 1.2 获取用户详情

**接口**: `GET /api/v1/admin/users/{user_id}`

**示例**:
```bash
curl -X GET "http://localhost:8000/api/v1/admin/users/{user_id}" \
  -H "Authorization: Bearer YOUR_ADMIN_TOKEN"
```

### 1.3 修改用户角色

**接口**: `PUT /api/v1/admin/users/{user_id}/role`

**参数**:
- `new_role`: 新角色 (admin/teacher/student)

**示例**:
```bash
curl -X PUT "http://localhost:8000/api/v1/admin/users/{user_id}/role?new_role=teacher" \
  -H "Authorization: Bearer YOUR_ADMIN_TOKEN"
```

**注意**: 管理员不能修改自己的角色。

### 1.4 删除用户

**接口**: `DELETE /api/v1/admin/users/{user_id}`

**示例**:
```bash
curl -X DELETE "http://localhost:8000/api/v1/admin/users/{user_id}" \
  -H "Authorization: Bearer YOUR_ADMIN_TOKEN"
```

**注意**: 
- 管理员不能删除自己的账户
- 删除用户会级联删除其所有关联数据

### 1.5 获取系统统计数据

**接口**: `GET /api/v1/admin/stats`

**示例**:
```bash
curl -X GET "http://localhost:8000/api/v1/admin/stats" \
  -H "Authorization: Bearer YOUR_ADMIN_TOKEN"
```

**响应**:
```json
{
  "total_users": 150,
  "total_teachers": 30,
  "total_students": 118,
  "total_classes": 25,
  "total_poetry": 500,
  "total_teaching_materials": 1200,
  "total_quizzes": 800
}
```

## 2. 成就管理

### 2.1 获取所有成就定义

**接口**: `GET /api/v1/achievements/admin/all`

**示例**:
```bash
curl -X GET "http://localhost:8000/api/v1/achievements/admin/all" \
  -H "Authorization: Bearer YOUR_ADMIN_TOKEN"
```

### 2.2 创建成就

**接口**: `POST /api/v1/achievements`

**请求体**:
```json
{
  "name": "初出茅庐",
  "description": "完成第一次测验",
  "icon_url": "https://example.com/icons/first_quiz.png",
  "trigger_condition": {
    "event_type": "quiz_completed",
    "threshold": 1
  },
  "points": 10
}
```

**示例**:
```bash
curl -X POST "http://localhost:8000/api/v1/achievements" \
  -H "Authorization: Bearer YOUR_ADMIN_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "初出茅庐",
    "description": "完成第一次测验",
    "trigger_condition": {
      "event_type": "quiz_completed",
      "threshold": 1
    },
    "points": 10
  }'
```

**触发条件说明**:
- `event_type`: 事件类型（必填）
  - `quiz_completed`: 完成测验
  - `material_generated`: 生成教学材料
  - `poetry_created`: 创建诗词
  - `class_created`: 创建班级
  - 等等...
- `threshold`: 阈值（可选），如完成10次测验
- `target_value`: 目标值（可选），如得分>=90

### 2.3 更新成就

**接口**: `PUT /api/v1/achievements/{achievement_id}`

**请求体**:
```json
{
  "description": "完成第一次测验并获得60分以上",
  "points": 15
}
```

**示例**:
```bash
curl -X PUT "http://localhost:8000/api/v1/achievements/{achievement_id}" \
  -H "Authorization: Bearer YOUR_ADMIN_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "description": "完成第一次测验并获得60分以上",
    "points": 15
  }'
```

### 2.4 删除成就

**接口**: `DELETE /api/v1/achievements/{achievement_id}`

**示例**:
```bash
curl -X DELETE "http://localhost:8000/api/v1/achievements/{achievement_id}" \
  -H "Authorization: Bearer YOUR_ADMIN_TOKEN"
```

**注意**: 删除成就定义不会删除用户已解锁的记录。

## 3. 基础数据管理

### 3.1 学段数据管理

#### 3.1.1 获取所有学段

**接口**: `GET /api/v1/admin/grade-levels`

**示例**:
```bash
curl -X GET "http://localhost:8000/api/v1/admin/grade-levels" \
  -H "Authorization: Bearer YOUR_ADMIN_TOKEN"
```

**响应**:
```json
[
  {
    "id": "uuid",
    "name": "primary",
    "display_name": "小学",
    "order": 1,
    "created_at": "2024-01-01T00:00:00Z"
  },
  {
    "id": "uuid",
    "name": "middle",
    "display_name": "初中",
    "order": 2,
    "created_at": "2024-01-01T00:00:00Z"
  }
]
```

#### 3.1.2 创建学段

**接口**: `POST /api/v1/admin/grade-levels`

**请求体**:
```json
{
  "name": "primary",
  "display_name": "小学",
  "order": 1
}
```

**示例**:
```bash
curl -X POST "http://localhost:8000/api/v1/admin/grade-levels" \
  -H "Authorization: Bearer YOUR_ADMIN_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "primary",
    "display_name": "小学",
    "order": 1
  }'
```

#### 3.1.3 更新学段

**接口**: `PUT /api/v1/admin/grade-levels/{grade_level_id}`

**请求体**:
```json
{
  "display_name": "小学阶段",
  "order": 1
}
```

#### 3.1.4 删除学段

**接口**: `DELETE /api/v1/admin/grade-levels/{grade_level_id}`

**注意**: 如果有诗词关联此学段，删除会失败。

### 3.2 教材版本数据管理

#### 3.2.1 获取所有教材版本

**接口**: `GET /api/v1/admin/textbook-versions`

**示例**:
```bash
curl -X GET "http://localhost:8000/api/v1/admin/textbook-versions" \
  -H "Authorization: Bearer YOUR_ADMIN_TOKEN"
```

**响应**:
```json
[
  {
    "id": "uuid",
    "name": "renjiao",
    "display_name": "人教版",
    "publisher": "人民教育出版社",
    "created_at": "2024-01-01T00:00:00Z"
  }
]
```

#### 3.2.2 创建教材版本

**接口**: `POST /api/v1/admin/textbook-versions`

**请求体**:
```json
{
  "name": "renjiao",
  "display_name": "人教版",
  "publisher": "人民教育出版社"
}
```

**示例**:
```bash
curl -X POST "http://localhost:8000/api/v1/admin/textbook-versions" \
  -H "Authorization: Bearer YOUR_ADMIN_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "renjiao",
    "display_name": "人教版",
    "publisher": "人民教育出版社"
  }'
```

#### 3.2.3 更新教材版本

**接口**: `PUT /api/v1/admin/textbook-versions/{textbook_id}`

**请求体**:
```json
{
  "display_name": "人教版（新版）",
  "publisher": "人民教育出版社"
}
```

#### 3.2.4 删除教材版本

**接口**: `DELETE /api/v1/admin/textbook-versions/{textbook_id}`

**注意**: 如果有诗词关联此教材版本，删除会失败。

## 4. 初始化基础数据

系统提供了初始化脚本来创建默认的学段和教材版本数据。

**运行初始化脚本**:
```bash
cd backend
python init_basic_data.py
```

**默认创建的数据**:

学段:
- primary (小学)
- middle (初中)
- high (高中)

教材版本:
- renjiao (人教版)
- beishida (北师大版)
- sujiao (苏教版)
- yuwen (语文版)
- hunan (湘教版)
- shanghai (沪教版)

## 5. 权限说明

所有管理员接口都需要：
1. 有效的JWT令牌
2. 用户角色为 `admin`

如果权限不足，会返回 `403 Forbidden` 错误。

## 6. 错误处理

常见错误响应：

**401 Unauthorized** - 未登录或令牌无效
```json
{
  "error": {
    "code": "1001",
    "message": "未授权访问"
  }
}
```

**403 Forbidden** - 权限不足
```json
{
  "error": {
    "code": "1004",
    "message": "权限不足"
  }
}
```

**404 Not Found** - 资源不存在
```json
{
  "error": {
    "code": "3001",
    "message": "资源不存在"
  }
}
```

**400 Bad Request** - 请求参数错误
```json
{
  "error": {
    "code": "2001",
    "message": "请求参数验证失败",
    "details": [...]
  }
}
```

## 7. 最佳实践

1. **用户管理**:
   - 定期审查用户列表，清理不活跃账户
   - 谨慎修改用户角色，确保权限分配合理
   - 删除用户前确认其数据已备份

2. **成就管理**:
   - 设计合理的成就触发条件，避免过于简单或困难
   - 成就积分应与难度相匹配
   - 定期检查成就解锁情况，调整触发条件

3. **基础数据管理**:
   - 初始化后尽量不要删除基础数据
   - 如需修改，先检查关联数据
   - 保持学段和教材版本的命名规范

## 8. 安全建议

1. 管理员账户应使用强密码
2. 定期更换管理员密码
3. 记录所有管理操作日志
4. 限制管理员账户数量
5. 不要在生产环境中使用默认管理员账户

## 9. 故障排查

### 问题：无法访问管理员接口

**解决方案**:
1. 检查用户角色是否为 `admin`
2. 检查JWT令牌是否有效
3. 检查请求头是否包含正确的Authorization

### 问题：删除基础数据失败

**解决方案**:
1. 检查是否有诗词关联此数据
2. 先解除关联或删除关联数据
3. 然后再删除基础数据

### 问题：初始化脚本运行失败

**解决方案**:
1. 检查数据库连接是否正常
2. 检查环境变量配置
3. 查看错误日志获取详细信息

## 10. 相关文档

- [API文档](http://localhost:8000/docs) - 完整的API接口文档
- [认证使用指南](AUTH_USAGE.md) - 用户认证和授权
- [成就系统使用指南](ACHIEVEMENT_QUICK_START.md) - 成就系统详细说明
