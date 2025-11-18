# 大纲内容保存问题调试指南

## 问题描述

前端提示"保存失败"，但 OPTIONS 预检请求返回 200 OK。

## 已修复的问题

✅ CORS OPTIONS 预检请求现在返回 200 OK
✅ 添加了详细的错误日志和调试信息

## 调试步骤

### 1. 检查浏览器控制台

打开浏览器开发者工具（F12），查看：

**Console 标签页：**
- 查找红色错误信息
- 查找 "保存响应:" 日志（成功时）
- 查找 "保存内容失败:" 日志（失败时）
- 查找 "错误详情:" 和 "错误状态码:" 日志

**Network 标签页：**
1. 找到 PATCH 请求到 `/api/v1/syllabi/{id}`
2. 查看请求详情：
   - **Headers**: 检查 Authorization 头是否存在
   - **Payload**: 检查 `original_content` 字段是否正确
   - **Response**: 查看服务器返回的错误信息

### 2. 检查后端日志

查看后端控制台输出，查找：

```
INFO - Updating syllabus content: {id} by user {user_id}
DEBUG - Content length: {length}
```

**成功时：**
```
INFO - Syllabus content updated successfully: {id} by user {user_id}
```

**失败时：**
```
WARNING - Syllabus not found or access denied: {id}
或
ERROR - Failed to update syllabus content: {error}
```

### 3. 常见问题排查

#### 问题 1: 401 Unauthorized（未授权）

**症状：**
- 浏览器控制台显示 401 错误
- 后端日志显示 "Not authenticated"

**原因：**
- Token 过期
- Token 无效
- 未登录

**解决方法：**
1. 重新登录
2. 检查 localStorage 中的 auth.token 是否存在
3. 检查 token 是否在请求头中正确发送

#### 问题 2: 404 Not Found（资源不存在）

**症状：**
- 浏览器控制台显示 404 错误
- 后端日志显示 "Syllabus not found or access denied"

**原因：**
- 大纲 ID 不存在
- 大纲不属于当前用户

**解决方法：**
1. 检查 URL 中的大纲 ID 是否正确
2. 确认当前用户有权访问该大纲
3. 刷新页面重新获取大纲详情

#### 问题 3: 422 Unprocessable Entity（数据验证失败）

**症状：**
- 浏览器控制台显示 422 错误
- 错误详情包含验证错误信息

**原因：**
- `original_content` 字段为空
- `original_content` 字段超过最大长度（50000字符）
- 请求体格式不正确

**解决方法：**
1. 检查内容是否为空
2. 检查内容长度是否超过限制
3. 确认请求体格式为 JSON

#### 问题 4: 500 Internal Server Error（服务器内部错误）

**症状：**
- 浏览器控制台显示 500 错误
- 后端日志显示详细的错误堆栈

**原因：**
- 数据库连接失败
- 数据库操作失败
- 其他服务器错误

**解决方法：**
1. 检查后端日志中的详细错误信息
2. 检查数据库连接是否正常
3. 检查数据库表结构是否正确

### 4. 使用测试脚本

运行测试脚本验证 API 端点：

```bash
python test_patch_syllabus.py
```

**获取测试 Token：**
1. 在浏览器中登录系统
2. 打开开发者工具（F12）
3. 进入 Application 标签页
4. 展开 Local Storage
5. 找到 `auth` 键
6. 复制其中的 `token` 值
7. 将 token 值替换到测试脚本中

### 5. 手动测试 API

使用 PowerShell 测试：

```powershell
# 设置变量
$token = "your_token_here"
$syllabusId = "your_syllabus_id_here"
$baseUrl = "http://localhost:8000/api/v1"

# 测试 OPTIONS 请求
Invoke-WebRequest `
  -Uri "$baseUrl/syllabi/$syllabusId" `
  -Method OPTIONS `
  -Headers @{
    "Origin"="http://localhost:8080";
    "Access-Control-Request-Method"="PATCH";
    "Access-Control-Request-Headers"="authorization,content-type"
  }

# 测试 PATCH 请求
$body = @{
  original_content = "测试内容"
} | ConvertTo-Json

Invoke-WebRequest `
  -Uri "$baseUrl/syllabi/$syllabusId" `
  -Method PATCH `
  -Headers @{
    "Authorization"="Bearer $token";
    "Content-Type"="application/json";
    "Origin"="http://localhost:8080"
  } `
  -Body $body
```

## 代码修改说明

### 前端修改（frontend/src/views/syllabus/SyllabusDetail.vue）

添加了详细的错误日志：

```javascript
catch (error) {
  console.error('保存内容失败:', error)
  console.error('错误详情:', error.response?.data)
  console.error('错误状态码:', error.response?.status)
  
  // 显示更详细的错误信息
  const errorMsg = error.response?.data?.detail || 
                   error.response?.data?.message || 
                   error.message || 
                   '保存内容失败'
  ElMessage.error(errorMsg)
}
```

### 后端修改（backend/routers/syllabus_router.py）

添加了详细的日志记录：

```python
logger.info(f"Updating syllabus content: {syllabus_id} by user {current_user.id}")
logger.debug(f"Content length: {len(content_update.original_content)}")

# ... 处理逻辑 ...

logger.info(f"Syllabus content updated successfully: {syllabus_id} by user {current_user.id}")
```

## 下一步操作

1. **清除浏览器缓存**：有时缓存的旧代码会导致问题
2. **重启前端开发服务器**：确保使用最新的代码
3. **重启后端服务器**：确保使用最新的代码
4. **查看浏览器控制台**：按照上述步骤检查错误信息
5. **查看后端日志**：查找详细的错误信息

## 联系支持

如果问题仍然存在，请提供以下信息：

1. 浏览器控制台的完整错误信息（截图或文本）
2. 后端日志的相关部分（包括错误堆栈）
3. Network 标签页中 PATCH 请求的详细信息
4. 使用的浏览器和版本
5. 操作系统信息

## 相关文件

- `frontend/src/views/syllabus/SyllabusDetail.vue` - 前端大纲详情页面
- `backend/routers/syllabus_router.py` - 后端大纲路由
- `backend/schemas.py` - 数据验证 Schema
- `backend/main.py` - CORS 配置和中间件
- `test_patch_syllabus.py` - API 测试脚本
