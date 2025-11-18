# 认证与授权系统使用指南

## 概述

本系统实现了完整的JWT认证和基于角色的访问控制（RBAC）机制。

## 核心功能

### 1. 密码哈希与验证

使用bcrypt算法进行密码哈希：

```python
from auth import hash_password, verify_password

# 哈希密码
hashed = hash_password("my_password")

# 验证密码
is_valid = verify_password("my_password", hashed)
```

### 2. JWT令牌生成与验证

```python
from auth import create_access_token, verify_token

# 生成令牌
token = create_access_token(data={"sub": str(user_id), "role": "teacher"})

# 验证令牌
payload = verify_token(token)
```

### 3. 获取当前用户

在路由中使用依赖注入获取当前认证用户：

```python
from fastapi import APIRouter, Depends
from auth import get_current_user
from models import User

router = APIRouter()

@router.get("/protected")
def protected_route(current_user: User = Depends(get_current_user)):
    return {"message": f"Hello {current_user.username}"}
```

### 4. 角色权限控制

使用`require_role`装饰器限制访问：

```python
from auth import require_role, require_admin, require_teacher
from models import UserRole

# 方式1: 使用装饰器工厂
@router.post("/teacher-only")
def teacher_only_route(current_user: User = Depends(require_role(UserRole.TEACHER))):
    return {"message": "Teacher access"}

# 方式2: 使用预定义的快捷方式
@router.get("/admin-only")
def admin_only_route(current_user: User = Depends(require_admin)):
    return {"message": "Admin access"}

# 方式3: 允许多个角色
@router.get("/teacher-or-admin")
def multi_role_route(
    current_user: User = Depends(require_role(UserRole.TEACHER, UserRole.ADMIN))
):
    return {"message": "Teacher or Admin access"}
```

### 5. 数据隔离

确保用户只能访问自己的数据：

```python
from auth import check_resource_ownership
from rbac_utils import verify_poetry_ownership

@router.get("/poetry/{poetry_id}")
def get_poetry(
    poetry_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    # 验证所有权
    verify_poetry_ownership(db, poetry_id, current_user)
    
    # 获取诗词
    poetry = db.query(Poetry).filter(Poetry.id == poetry_id).first()
    return poetry
```

### 6. 查询过滤

为查询添加用户过滤：

```python
from rbac_utils import get_user_filtered_query

@router.get("/my-poetry")
def get_my_poetry(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    # 构建查询
    query = db.query(Poetry)
    
    # 添加用户过滤（管理员可以看到所有，其他用户只能看到自己的）
    query = get_user_filtered_query(query, current_user, Poetry.user_id)
    
    poetry_list = query.all()
    return poetry_list
```

## API端点

### 认证端点

#### 注册用户
```
POST /api/v1/auth/register
Content-Type: application/json

{
  "username": "teacher1",
  "email": "teacher@example.com",
  "password": "password123",
  "role": "teacher"
}
```

#### 登录
```
POST /api/v1/auth/login
Content-Type: application/json

{
  "username": "teacher1",
  "password": "password123"
}

Response:
{
  "access_token": "eyJhbGc...",
  "token_type": "bearer",
  "user": {
    "id": "uuid",
    "username": "teacher1",
    "email": "teacher@example.com",
    "role": "teacher",
    "created_at": "2024-01-01T00:00:00"
  }
}
```

#### 获取当前用户信息
```
GET /api/v1/auth/me
Authorization: Bearer <token>
```

#### 更新用户信息
```
PUT /api/v1/auth/me
Authorization: Bearer <token>
Content-Type: application/json

{
  "email": "newemail@example.com",
  "avatar_url": "https://example.com/avatar.jpg"
}
```

#### 修改密码
```
POST /api/v1/auth/change-password
Authorization: Bearer <token>
Content-Type: application/json

{
  "old_password": "oldpass123",
  "new_password": "newpass456"
}
```

### 管理员端点（仅管理员可访问）

#### 获取所有用户
```
GET /api/v1/admin/users?role=teacher&skip=0&limit=100
Authorization: Bearer <admin_token>
```

#### 获取指定用户
```
GET /api/v1/admin/users/{user_id}
Authorization: Bearer <admin_token>
```

#### 修改用户角色
```
PUT /api/v1/admin/users/{user_id}/role?new_role=teacher
Authorization: Bearer <admin_token>
```

#### 删除用户
```
DELETE /api/v1/admin/users/{user_id}
Authorization: Bearer <admin_token>
```

#### 获取系统统计
```
GET /api/v1/admin/stats
Authorization: Bearer <admin_token>
```

## 角色说明

系统支持三种角色：

1. **admin**: 管理员
   - 可以访问所有资源
   - 可以管理所有用户
   - 可以查看系统统计

2. **teacher**: 教师
   - 可以创建和管理班级
   - 可以生成教学资源
   - 可以查看学生学情
   - 只能访问自己创建的资源

3. **student**: 学生
   - 可以加入班级
   - 可以完成测验
   - 可以查看错题本
   - 只能访问自己的数据

## 错误处理

系统会返回以下HTTP状态码：

- `401 Unauthorized`: 未认证或令牌无效
- `403 Forbidden`: 权限不足
- `404 Not Found`: 资源不存在
- `400 Bad Request`: 请求参数错误

错误响应格式：
```json
{
  "error": {
    "code": "1004",
    "message": "权限不足",
    "details": null
  },
  "request_id": "uuid"
}
```

## 安全最佳实践

1. **密码要求**: 至少6个字符
2. **令牌有效期**: 24小时（可在config.py中配置）
3. **密码存储**: 使用bcrypt哈希，不存储明文
4. **数据隔离**: 非管理员用户只能访问自己的数据
5. **HTTPS**: 生产环境必须使用HTTPS传输令牌

## 测试

使用curl测试API：

```bash
# 注册用户
curl -X POST http://localhost:8000/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{"username":"test1","email":"test@example.com","password":"pass123","role":"teacher"}'

# 登录
curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"test1","password":"pass123"}'

# 获取当前用户信息（需要替换<token>）
curl -X GET http://localhost:8000/api/v1/auth/me \
  -H "Authorization: Bearer <token>"
```

## 扩展

如需添加新的权限检查，可以：

1. 在`rbac_utils.py`中添加新的验证函数
2. 在`auth.py`中添加新的角色依赖
3. 在路由中使用这些函数进行权限控制
