# 安全增强实施总结

本文档总结了任务14"安全增强"的实施内容。

## 14.1 速率限制与数据脱敏

### 实施内容

#### 1. 速率限制（Rate Limiting）

**新增文件：**
- `backend/rate_limits.py` - 集中管理速率限制规则

**速率限制规则：**
```python
# 认证相关
AUTH_LOGIN = "5/minute"           # 登录：每分钟5次
AUTH_REGISTER = "5/minute"        # 注册：每分钟5次
AUTH_PASSWORD_CHANGE = "3/minute" # 修改密码：每分钟3次

# AI生成相关
AI_GENERATE_MATERIAL = "10/hour"  # 生成教学材料：每小时10次
AI_GENERATE_EXERCISE = "10/hour"  # 生成练习题：每小时10次
AI_GENERATE_COURSE = "5/hour"     # 生成课程设计：每小时5次
AI_ANALYZE_SYLLABUS = "5/hour"    # 分析大纲：每小时5次

# 文件上传相关
FILE_UPLOAD = "20/hour"           # 文件上传：每小时20次

# 测验相关
QUIZ_CREATE = "30/hour"           # 创建测验：每小时30次
QUIZ_SUBMIT = "50/hour"           # 提交测验：每小时50次

# 通用API
API_DEFAULT = "100/minute"        # 默认限制：每分钟100次
API_STRICT = "30/minute"          # 严格限制：每分钟30次
```

**已应用速率限制的端点：**
- `POST /api/v1/auth/register` - 用户注册
- `POST /api/v1/auth/login` - 用户登录
- `POST /api/v1/auth/change-password` - 修改密码
- `POST /api/v1/teaching-materials` - 生成教学材料
- `POST /api/v1/teaching-materials/batch` - 批量生成教学材料
- `POST /api/v1/syllabi/upload` - 上传教学大纲

**技术实现：**
- 使用 `slowapi` 库实现速率限制
- 基于客户端IP地址进行限流
- 超过限制时返回 429 Too Many Requests 错误

#### 2. 数据脱敏

**已实现的脱敏函数（encryption_service.py）：**

```python
def mask_api_key(api_key: str) -> str:
    """API密钥脱敏：sk-abc***xyz"""
    if len(api_key) <= 8:
        return "***"
    return f"{api_key[:4]}***{api_key[-4:]}"

def mask_email(email: str) -> str:
    """邮箱脱敏：us***r@example.com"""
    local, domain = email.split('@')
    if len(local) <= 3:
        masked_local = local[0] + '***'
    else:
        masked_local = local[:2] + '***' + local[-1]
    return f"{masked_local}@{domain}"
```

**应用场景：**
- API密钥列表查询时自动脱敏显示
- 日志记录中的敏感信息脱敏
- 用户信息展示时的邮箱脱敏

## 14.2 输入验证与安全配置

### 实施内容

#### 1. 输入验证增强

**新增文件：**
- `backend/security_validators.py` - 安全验证模块

**InputValidator 类功能：**

```python
# SQL注入检测
check_sql_injection(value: str) -> bool

# XSS攻击检测
check_xss(value: str) -> bool

# 路径遍历攻击检测
check_path_traversal(value: str) -> bool

# 字符串清理
sanitize_string(value: str, max_length: int) -> str

# 综合安全验证
validate_safe_input(value: str, field_name: str) -> str
```

**Pydantic模型验证增强：**

在 `schemas.py` 中为以下模型添加了安全验证：

1. **UserRegister** - 用户注册
   - 用户名：字母数字下划线验证 + SQL注入/XSS检测
   - 密码：强度验证

2. **PoetryCreate** - 创建诗词
   - 标题、作者、朝代：文本清理和长度限制
   - 内容、翻译、注释：XSS检测和字符清理

3. **ClassCreate** - 创建班级
   - 班级名称和描述：安全验证和字符清理

#### 2. 文件上传安全检查

**FileSecurityValidator 类功能：**

```python
# 文件扩展名验证
validate_file_extension(filename: str) -> Tuple[bool, str]

# 文件大小验证
validate_file_size(file_size: int, file_type: str) -> Tuple[bool, str]

# MIME类型验证
validate_mime_type(filename: str, content_type: str) -> Tuple[bool, str]

# 文件内容验证（可选，需要python-magic）
validate_file_content(file_path: str, expected_ext: str) -> Tuple[bool, str]

# 综合文件验证
validate_upload_file(file: UploadFile, file_type: str) -> Tuple[bool, str]

# 文件名清理
sanitize_filename(filename: str) -> str
```

**安全特性：**
- 白名单机制：只允许特定扩展名的文件
- 黑名单机制：拒绝危险扩展名（.exe, .bat, .sh等）
- 文件大小限制：文档50MB，图片10MB
- MIME类型验证：检查Content-Type头
- 文件名清理：移除危险字符和路径遍历符号
- 可选的文件内容验证（使用python-magic）

**已应用的端点：**
- `POST /api/v1/syllabi/upload` - 教学大纲上传

#### 3. CORS安全配置

**更新的CORS配置（config.py）：**

```python
CORS_ORIGINS: List[str] = ["http://localhost:8080", "http://localhost:3000"]
CORS_ALLOW_CREDENTIALS: bool = True
CORS_ALLOW_METHODS: List[str] = ["GET", "POST", "PUT", "DELETE", "OPTIONS"]
CORS_ALLOW_HEADERS: List[str] = ["*"]
CORS_MAX_AGE: int = 600  # 10分钟
```

**安全特性：**
- 明确指定允许的源（避免使用通配符*）
- 限制允许的HTTP方法
- 设置预检请求缓存时间

#### 4. 请求体大小限制

**新增中间件（main.py）：**

```python
@app.middleware("http")
async def limit_request_body_size(request: Request, call_next):
    """限制请求体大小"""
    # 普通请求：10MB
    # 文件上传：50MB
```

**配置项（config.py）：**
```python
MAX_REQUEST_BODY_SIZE: int = 10485760  # 10MB for regular requests
MAX_UPLOAD_SIZE: int = 52428800  # 50MB for file uploads
```

#### 5. 安全响应头

**新增的安全响应头（main.py）：**

```python
X-Content-Type-Options: nosniff          # 防止MIME类型嗅探
X-Frame-Options: DENY                    # 防止点击劫持
X-XSS-Protection: 1; mode=block          # 启用XSS过滤
Strict-Transport-Security: max-age=31536000  # 强制HTTPS
```

## 安全配置项

**新增配置（config.py）：**

```python
# 安全配置
MAX_REQUEST_BODY_SIZE: int = 10485760  # 10MB for regular requests
ENABLE_CONTENT_SECURITY: bool = True    # 启用内容安全检查
ENABLE_FILE_CONTENT_VALIDATION: bool = False  # 文件内容验证（需要python-magic）
```

## 使用示例

### 1. 为新端点添加速率限制

```python
from rate_limits import limiter, RateLimits
from fastapi import Request

@router.post("/some-endpoint")
@limiter.limit(RateLimits.API_DEFAULT)
async def some_endpoint(request: Request, ...):
    # 端点逻辑
    pass
```

### 2. 验证用户输入

```python
from security_validators import InputValidator

# 在Pydantic模型中
@validator('field_name')
def validate_field(cls, v):
    InputValidator.validate_safe_input(v, "字段名")
    return InputValidator.sanitize_string(v, max_length=200)
```

### 3. 验证文件上传

```python
from security_validators import FileSecurityValidator

async def upload_file(file: UploadFile):
    # 验证文件
    is_valid, error_msg = await FileSecurityValidator.validate_upload_file(
        file, 
        file_type='document'
    )
    if not is_valid:
        raise HTTPException(status_code=400, detail=error_msg)
    
    # 清理文件名
    safe_filename = FileSecurityValidator.sanitize_filename(file.filename)
```

## 测试建议

### 1. 速率限制测试

```bash
# 测试登录速率限制（应在第6次请求时返回429）
for i in {1..10}; do
  curl -X POST http://localhost:8000/api/v1/auth/login \
    -H "Content-Type: application/json" \
    -d '{"username":"test","password":"test"}'
  echo "Request $i"
done
```

### 2. 输入验证测试

```bash
# 测试SQL注入防护
curl -X POST http://localhost:8000/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{"username":"admin OR 1=1--","email":"test@test.com","password":"test123","role":"student"}'

# 测试XSS防护
curl -X POST http://localhost:8000/api/v1/classes \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{"name":"<script>alert(1)</script>","description":"test"}'
```

### 3. 文件上传安全测试

```bash
# 测试危险文件扩展名
curl -X POST http://localhost:8000/api/v1/syllabi/upload \
  -H "Authorization: Bearer <token>" \
  -F "file=@malicious.exe"

# 测试文件大小限制
curl -X POST http://localhost:8000/api/v1/syllabi/upload \
  -H "Authorization: Bearer <token>" \
  -F "file=@large_file.pdf"
```

## 安全最佳实践

1. **定期审查速率限制规则**：根据实际使用情况调整限制值
2. **监控异常请求**：关注触发速率限制的IP地址
3. **日志审计**：定期检查安全相关的日志记录
4. **更新依赖**：保持slowapi和其他安全库的最新版本
5. **生产环境配置**：
   - 设置更严格的CORS源
   - 启用HTTPS
   - 配置防火墙和WAF
   - 使用环境变量管理敏感配置

## 依赖项

已包含在 `requirements.txt` 中：
- `slowapi==0.1.9` - 速率限制
- `cryptography==41.0.7` - 加密服务

可选依赖（用于文件内容验证）：
- `python-magic` - 文件类型检测

## 注意事项

1. **速率限制基于IP**：如果应用部署在负载均衡器后，需要配置正确的IP获取方式
2. **文件内容验证**：python-magic是可选的，如果未安装会跳过内容验证
3. **性能影响**：输入验证会增加少量处理时间，但对安全性至关重要
4. **日志记录**：所有安全事件都会记录到日志中，便于审计

## 后续改进建议

1. **实现基于用户的速率限制**：当前基于IP，可以改为基于用户ID
2. **添加验证码**：对于登录、注册等敏感操作
3. **实现IP黑名单**：自动封禁恶意IP
4. **增强密码策略**：要求更复杂的密码（大小写、数字、特殊字符）
5. **实现审计日志**：记录所有敏感操作
6. **添加CSP头**：Content-Security-Policy响应头
7. **实现请求签名**：防止重放攻击
