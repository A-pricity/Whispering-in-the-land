# 头像上传 API 路径修复

## 问题描述

用户在上传头像时遇到 404 错误：
```
POST /api/v1/users/avatar HTTP/1.1" 404 Not Found
```

## 问题原因

前端和后端的 API 路径不匹配：
- **前端调用**: `/api/v1/users/avatar`
- **后端路由**: `/api/v1/auth/avatar`

## 解决方案

修改前端 `auth.js` store 中的 API 调用路径，使其与后端路由一致。

### 修改文件

`frontend/src/stores/auth.js`

### 修改内容

**修改前：**
```javascript
// 上传头像
async function uploadAvatar(file) {
  const response = await api.post('/users/avatar', formData, {
    headers: {
      'Content-Type': 'multipart/form-data'
    }
  })
  // ...
}

// 删除头像
async function deleteAvatar() {
  await api.delete('/users/avatar')
  // ...
}
```

**修改后：**
```javascript
// 上传头像
async function uploadAvatar(file) {
  const response = await api.post('/auth/avatar', formData, {
    headers: {
      'Content-Type': 'multipart/form-data'
    }
  })
  // ...
}

// 删除头像
async function deleteAvatar() {
  await api.delete('/auth/avatar')
  // ...
}
```

## 后端路由配置

后端的头像上传路由已在 `backend/routers/auth_router.py` 中正确实现：

```python
@router.post("/avatar", response_model=dict)
async def upload_avatar(
    request: Request,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """上传用户头像"""
    # ...

@router.delete("/avatar", response_model=MessageResponse)
async def delete_avatar(
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """删除用户头像"""
    # ...
```

并在 `backend/main.py` 中注册：
```python
app.include_router(auth_router.router, prefix="/api/v1/auth", tags=["Authentication"])
```

因此完整的 API 路径是：
- 上传头像: `POST /api/v1/auth/avatar`
- 删除头像: `DELETE /api/v1/auth/avatar`

## 功能特性

### 上传头像
- 支持格式：JPEG、PNG、GIF
- 最大文件大小：5MB
- 自动调整大小：200x200 像素
- 中心裁剪保持纵横比
- 自动删除旧头像文件

### 删除头像
- 删除头像文件
- 清除数据库中的头像 URL
- 恢复为默认状态

## 测试验证

修复后，头像上传功能应该正常工作：
1. 登录系统
2. 进入个人中心
3. 点击"选择图片"或拖拽图片到上传区域
4. 上传成功后，头像应该立即更新
5. 可以点击"删除头像"按钮删除头像

## 相关文件

- `frontend/src/stores/auth.js` - 认证 store（已修复）
- `frontend/src/views/Profile.vue` - 个人中心页面
- `frontend/src/components/AvatarUpload.vue` - 头像上传组件
- `backend/routers/auth_router.py` - 认证路由（后端）
- `backend/main.py` - 主应用（路由注册）
