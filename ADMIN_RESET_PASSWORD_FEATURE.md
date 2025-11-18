# 管理员重置用户密码功能

## 功能概述

管理员可以在用户管理页面重置任何用户的密码，无需知道用户的原密码。

## 后端实现

### API 端点

**路径**: `POST /api/v1/admin/users/{user_id}/reset-password`

**权限**: 仅管理员

**参数**:
- `user_id` (路径参数): 用户ID
- `new_password` (查询参数): 新密码（至少6位）

**请求示例**:
```http
POST /api/v1/admin/users/123e4567-e89b-12d3-a456-426614174000/reset-password?new_password=newpass123
Authorization: Bearer <admin_token>
```

**响应示例**:
```json
{
  "message": "用户 username 的密码已重置"
}
```

**错误响应**:
- `404 Not Found`: 用户不存在
- `401 Unauthorized`: 未登录或非管理员
- `500 Internal Server Error`: 服务器错误

### 代码实现

文件: `backend/routers/admin_router.py`

```python
@router.post("/users/{user_id}/reset-password", response_model=MessageResponse)
def reset_user_password(
    user_id: str,
    new_password: str = Query(..., min_length=6, description="新密码（至少6位）"),
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """
    重置用户密码（仅管理员）
    
    管理员可以重置任何用户的密码
    """
    from auth import hash_password
    
    # 查找目标用户
    target_user = db.query(User).filter(User.id == user_id).first()
    
    if not target_user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="用户不存在"
        )
    
    try:
        # 重置密码
        target_user.password_hash = hash_password(new_password)
        db.commit()
        
        logger.info(
            f"Admin {current_user.username} reset password for user {target_user.username}"
        )
        
        return MessageResponse(message=f"用户 {target_user.username} 的密码已重置")
        
    except Exception as e:
        db.rollback()
        logger.error(f"Error resetting user password: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="重置密码失败"
        )
```

### 安全特性

1. **权限验证**: 使用 `require_admin` 依赖确保只有管理员可以访问
2. **密码加密**: 使用 `hash_password` 函数对新密码进行加密存储
3. **日志记录**: 记录管理员重置密码的操作，便于审计
4. **密码长度验证**: 要求新密码至少6位
5. **事务处理**: 使用数据库事务确保数据一致性

## 前端实现

### 用户界面

文件: `frontend/src/views/admin/UserManagement.vue`

#### 1. 重置密码按钮

在用户列表的操作列中添加"重置密码"按钮：

```vue
<el-button
  type="warning"
  size="small"
  @click="handleResetPassword(row)"
>
  重置密码
</el-button>
```

#### 2. 重置密码对话框

包含以下字段：
- 用户名（只读）
- 新密码（密码输入框）
- 确认密码（密码输入框）
- 警告提示

```vue
<el-dialog v-model="passwordDialogVisible" title="重置用户密码" width="450px">
  <el-form :model="passwordForm" :rules="passwordRules" ref="passwordFormRef">
    <el-form-item label="用户名">
      <el-input v-model="passwordForm.username" disabled />
    </el-form-item>
    <el-form-item label="新密码" prop="newPassword">
      <el-input
        v-model="passwordForm.newPassword"
        type="password"
        placeholder="请输入新密码（至少6位）"
        show-password
      />
    </el-form-item>
    <el-form-item label="确认密码" prop="confirmPassword">
      <el-input
        v-model="passwordForm.confirmPassword"
        type="password"
        placeholder="请再次输入新密码"
        show-password
      />
    </el-form-item>
    <el-alert
      title="提示：重置密码后，用户需要使用新密码登录"
      type="warning"
      :closable="false"
      show-icon
    />
  </el-form>
</el-dialog>
```

#### 3. 表单验证

```javascript
const passwordRules = {
  newPassword: [
    { required: true, message: '请输入新密码', trigger: 'blur' },
    { min: 6, message: '密码长度至少6个字符', trigger: 'blur' }
  ],
  confirmPassword: [
    { required: true, validator: validateConfirmPassword, trigger: 'blur' }
  ]
}

const validateConfirmPassword = (rule, value, callback) => {
  if (value === '') {
    callback(new Error('请再次输入密码'))
  } else if (value !== passwordForm.value.newPassword) {
    callback(new Error('两次输入的密码不一致'))
  } else {
    callback()
  }
}
```

#### 4. API 调用

```javascript
const confirmPasswordReset = async () => {
  await passwordFormRef.value.validate(async (valid) => {
    if (!valid) return
    
    try {
      await ElMessageBox.confirm(
        `确定要重置用户 "${passwordForm.value.username}" 的密码吗？`,
        '确认重置',
        {
          confirmButtonText: '确定',
          cancelButtonText: '取消',
          type: 'warning'
        }
      )
      
      submitting.value = true
      await api.post(
        `/admin/users/${passwordForm.value.userId}/reset-password`,
        null,
        { params: { new_password: passwordForm.value.newPassword } }
      )
      
      ElMessage.success('密码重置成功')
      passwordDialogVisible.value = false
    } catch (error) {
      if (error !== 'cancel') {
        ElMessage.error(error.response?.data?.detail || '重置密码失败')
      }
    } finally {
      submitting.value = false
    }
  })
}
```

## 使用流程

### 管理员操作步骤

1. 登录管理员账号
2. 进入"管理后台" → "用户管理"
3. 在用户列表中找到需要重置密码的用户
4. 点击该用户行的"重置密码"按钮
5. 在弹出的对话框中输入新密码
6. 再次输入新密码进行确认
7. 点击"确定重置"按钮
8. 确认操作
9. 系统提示"密码重置成功"

### 用户后续操作

1. 用户使用新密码登录系统
2. 建议用户登录后立即修改密码

## 安全建议

### 管理员端

1. **密码强度**: 建议设置强密码（包含大小写字母、数字和特殊字符）
2. **密码通知**: 通过安全渠道（如邮件、短信）通知用户新密码
3. **临时密码**: 建议设置临时密码，要求用户首次登录后修改
4. **操作审计**: 定期检查密码重置日志，防止滥用

### 系统端

1. **权限控制**: 严格限制只有管理员可以重置密码
2. **日志记录**: 记录所有密码重置操作，包括操作者和目标用户
3. **密码加密**: 使用安全的哈希算法存储密码
4. **防暴力破解**: 可以考虑添加操作频率限制

## 测试验证

### 功能测试

1. ✅ 管理员可以成功重置用户密码
2. ✅ 重置后用户可以使用新密码登录
3. ✅ 密码长度验证正常工作（至少6位）
4. ✅ 两次密码输入不一致时提示错误
5. ✅ 非管理员无法访问重置密码功能
6. ✅ 重置不存在的用户时返回404错误

### 安全测试

1. ✅ 密码以加密形式存储在数据库中
2. ✅ 操作被记录在日志中
3. ✅ 需要二次确认才能执行重置
4. ✅ 权限验证正常工作

## 相关文件

### 后端
- `backend/routers/admin_router.py` - 管理员路由（已添加重置密码端点）
- `backend/auth.py` - 认证模块（密码加密函数）
- `backend/models.py` - 数据模型

### 前端
- `frontend/src/views/admin/UserManagement.vue` - 用户管理页面（已添加重置密码功能）
- `frontend/src/utils/api.js` - API 调用工具

## 未来改进

1. **密码策略**: 添加密码复杂度要求（大小写、数字、特殊字符）
2. **临时密码**: 支持生成临时密码，要求用户首次登录后修改
3. **邮件通知**: 自动发送邮件通知用户密码已被重置
4. **密码历史**: 防止用户使用最近使用过的密码
5. **批量操作**: 支持批量重置多个用户的密码
6. **密码生成器**: 提供随机密码生成功能
