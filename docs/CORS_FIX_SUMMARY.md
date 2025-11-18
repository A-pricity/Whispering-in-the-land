# CORS 预检请求 (OPTIONS) 400 错误修复总结

## 问题描述

前端在访问某些 API 端点时,浏览器会先发送 OPTIONS 预检请求,但服务器返回 400 Bad Request 错误,导致实际的 API 请求无法执行。

错误日志示例:
```
2025-11-13 20:25:12,882 - main - INFO - Request: OPTIONS /api/v1/syllabi/0374c4c5-ef49-4c1c-a5fc-f149d67f403b Status: 400 Time: 0.002s
```

## 根本原因

OPTIONS 请求在经过中间件处理时,被传递到了后续的处理流程,但由于缺少必要的 CORS 响应头,导致返回 400 错误。

## 修复方案

### 1. 修改请求体大小限制中间件 (`backend/main.py`)

**修改前:**
```python
@app.middleware("http")
async def limit_request_body_size(request: Request, call_next):
    """限制请求体大小"""
    # 跳过 OPTIONS 请求（CORS 预检）
    if request.method == "OPTIONS":
        response = await call_next(request)
        return response
    # ... 其他代码
```

**修改后:**
```python
@app.middleware("http")
async def limit_request_body_size(request: Request, call_next):
    """限制请求体大小"""
    # 跳过 OPTIONS 请求（CORS 预检）
    if request.method == "OPTIONS":
        # 直接返回成功响应，不需要调用 call_next
        return JSONResponse(
            content={},
            status_code=200,
            headers={
                "Access-Control-Allow-Origin": request.headers.get("origin", "*"),
                "Access-Control-Allow-Methods": ", ".join(settings.CORS_ALLOW_METHODS),
                "Access-Control-Allow-Headers": ", ".join(settings.CORS_ALLOW_HEADERS),
                "Access-Control-Allow-Credentials": str(settings.CORS_ALLOW_CREDENTIALS).lower(),
                "Access-Control-Max-Age": str(settings.CORS_MAX_AGE),
            }
        )
    # ... 其他代码
```

### 2. 优化请求ID和安全头中间件

添加了 OPTIONS 请求的早期返回,避免不必要的处理:

```python
@app.middleware("http")
async def add_request_id_and_security_headers(request: Request, call_next):
    """为每个请求添加唯一ID和安全响应头"""
    # OPTIONS 请求已在前面的中间件处理，这里不应该到达
    if request.method == "OPTIONS":
        return await call_next(request)
    # ... 其他代码
```

### 3. 移除冗余的全局 OPTIONS 处理器

由于 OPTIONS 请求已在中间件层面处理,移除了路由层面的处理器:

```python
# 修改前
@app.options("/{full_path:path}")
async def options_handler(full_path: str):
    """处理所有 OPTIONS 请求（CORS 预检）"""
    return JSONResponse(content={}, status_code=200)

# 修改后
# 全局 OPTIONS 处理器已在中间件中处理，此处不再需要
```

## 验证结果

使用 PowerShell 测试 OPTIONS 请求:

```powershell
Invoke-WebRequest -Uri "http://localhost:8000/api/v1/syllabi/test-id" `
  -Method OPTIONS `
  -Headers @{
    "Origin"="http://localhost:8080"; 
    "Access-Control-Request-Method"="GET"
  }
```

**成功响应:**
```
StatusCode        : 200
StatusDescription : OK
Headers           : {
  [access-control-allow-origin, http://localhost:8080],
  [access-control-allow-methods, GET, POST, PUT, DELETE, OPTIONS],
  [access-control-allow-headers, *],
  [access-control-allow-credentials, true],
  [access-control-max-age, 600]
}
```

## 技术要点

1. **中间件顺序很重要**: OPTIONS 请求应该在最早的中间件中处理,避免经过不必要的验证和处理流程

2. **CORS 头必须完整**: OPTIONS 响应必须包含所有必要的 CORS 头:
   - `Access-Control-Allow-Origin`
   - `Access-Control-Allow-Methods`
   - `Access-Control-Allow-Headers`
   - `Access-Control-Allow-Credentials`
   - `Access-Control-Max-Age`

3. **不要调用 call_next**: 对于 OPTIONS 请求,应该直接返回响应,而不是调用 `call_next(request)`,这样可以避免触发后续的中间件和路由处理

4. **Origin 头处理**: 从请求头中获取 `origin` 并在响应中返回,而不是使用通配符 `*`,这样可以支持 `credentials` 模式

## 相关配置

CORS 配置位于 `backend/config.py`:

```python
CORS_ORIGINS: List[str] = ["http://localhost:8080", "http://localhost:3000"]
CORS_ALLOW_CREDENTIALS: bool = True
CORS_ALLOW_METHODS: List[str] = ["GET", "POST", "PUT", "DELETE", "OPTIONS"]
CORS_ALLOW_HEADERS: List[str] = ["*"]
CORS_MAX_AGE: int = 600  # 10分钟
```

## 测试文件

创建了 `test_cors.html` 用于浏览器端测试 CORS 预检请求。

## 影响范围

此修复影响所有需要 CORS 预检的 API 请求,包括:
- 使用自定义请求头的请求
- 使用 PUT、DELETE、PATCH 等方法的请求
- Content-Type 不是简单类型的请求

## 后续建议

1. 在生产环境中,应该将 `CORS_ORIGINS` 配置为实际的前端域名,而不是使用通配符
2. 考虑添加 CORS 相关的监控和日志,以便及时发现和解决跨域问题
3. 定期审查 CORS 配置,确保安全性和功能性的平衡
