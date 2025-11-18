# API密钥管理模块文档

## 概述

API密钥管理模块提供了安全的多AI服务商密钥存储和管理功能。支持用户为不同的AI功能（如文本生成、图像生成）配置不同服务商的API密钥。

## 功能特性

### 1. 加密存储
- 使用Fernet对称加密算法加密存储API密钥
- 密钥在数据库中以加密形式存储，确保安全性
- 支持密钥的安全解密和使用

### 2. 多服务商支持
当前支持的AI服务提供商：
- **ModelScope (魔搭)**: `modelscope`
- **Zhipu (智谱)**: `zhipu`
- **OpenAI**: `openai`

### 3. 多功能类型支持
支持的AI功能类型：
- **文本生成**: `text_generation`
- **图像生成**: `image_generation`

### 4. 密钥激活机制
- 每个功能类型只能有一个激活的密钥
- 激活新密钥时，自动停用同功能类型的其他密钥
- 支持手动停用密钥

### 5. 脱敏显示
- API密钥在返回时自动脱敏
- 格式: `前4位***后4位` (例如: `sk-1***cdef`)
- 保护密钥安全，防止泄露

## API接口

### 1. 添加API密钥

**端点**: `POST /api/v1/api-keys`

**请求体**:
```json
{
  "provider": "modelscope",
  "function_type": "text_generation",
  "api_key": "your-api-key-here",
  "name": "我的魔搭密钥"
}
```

**响应**:
```json
{
  "id": "uuid",
  "provider": "modelscope",
  "function_type": "text_generation",
  "masked_key": "your***here",
  "name": "我的魔搭密钥",
  "is_active": false,
  "created_at": "2024-01-01T00:00:00Z"
}
```

### 2. 查看密钥列表

**端点**: `GET /api/v1/api-keys`

**响应**:
```json
[
  {
    "id": "uuid",
    "provider": "modelscope",
    "function_type": "text_generation",
    "masked_key": "your***here",
    "name": "我的魔搭密钥",
    "is_active": true,
    "created_at": "2024-01-01T00:00:00Z"
  }
]
```

### 3. 激活密钥

**端点**: `PUT /api/v1/api-keys/{key_id}/activate`

**响应**: 返回激活后的密钥信息

### 4. 停用密钥

**端点**: `PUT /api/v1/api-keys/{key_id}/deactivate`

**响应**: 返回停用后的密钥信息

### 5. 删除密钥

**端点**: `DELETE /api/v1/api-keys/{key_id}`

**响应**: 204 No Content

### 6. 查看单个密钥

**端点**: `GET /api/v1/api-keys/{key_id}`

**响应**: 返回密钥详细信息（脱敏）

## 使用示例

### Python客户端示例

```python
import requests

# 基础URL
BASE_URL = "http://localhost:8000/api/v1"

# 登录获取token
login_response = requests.post(f"{BASE_URL}/auth/login", json={
    "username": "teacher1",
    "password": "password123"
})
token = login_response.json()["access_token"]
headers = {"Authorization": f"Bearer {token}"}

# 1. 添加API密钥
create_response = requests.post(
    f"{BASE_URL}/api-keys",
    headers=headers,
    json={
        "provider": "modelscope",
        "function_type": "text_generation",
        "api_key": "your-modelscope-api-key",
        "name": "魔搭文本生成密钥"
    }
)
key_id = create_response.json()["id"]
print(f"创建密钥成功: {key_id}")

# 2. 激活密钥
activate_response = requests.put(
    f"{BASE_URL}/api-keys/{key_id}/activate",
    headers=headers
)
print(f"激活密钥成功: {activate_response.json()['is_active']}")

# 3. 查看所有密钥
list_response = requests.get(f"{BASE_URL}/api-keys", headers=headers)
print(f"密钥列表: {list_response.json()}")

# 4. 删除密钥
delete_response = requests.delete(
    f"{BASE_URL}/api-keys/{key_id}",
    headers=headers
)
print(f"删除密钥成功: {delete_response.status_code == 204}")
```

### JavaScript/TypeScript客户端示例

```typescript
const BASE_URL = 'http://localhost:8000/api/v1';

// 登录获取token
const loginResponse = await fetch(`${BASE_URL}/auth/login`, {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({
    username: 'teacher1',
    password: 'password123'
  })
});
const { access_token } = await loginResponse.json();

// 添加API密钥
const createResponse = await fetch(`${BASE_URL}/api-keys`, {
  method: 'POST',
  headers: {
    'Content-Type': 'application/json',
    'Authorization': `Bearer ${access_token}`
  },
  body: JSON.stringify({
    provider: 'zhipu',
    function_type: 'text_generation',
    api_key: 'your-zhipu-api-key',
    name: '智谱文本生成密钥'
  })
});
const keyData = await createResponse.json();
console.log('创建密钥成功:', keyData);

// 激活密钥
const activateResponse = await fetch(
  `${BASE_URL}/api-keys/${keyData.id}/activate`,
  {
    method: 'PUT',
    headers: { 'Authorization': `Bearer ${access_token}` }
  }
);
console.log('激活密钥成功:', await activateResponse.json());
```

## 安全注意事项

### 1. 加密密钥管理
- **ENCRYPTION_KEY** 必须妥善保管
- 生产环境必须使用强随机密钥
- 密钥丢失将导致无法解密已存储的API密钥
- 建议定期轮换加密密钥（需要重新加密所有密钥）

### 2. 生成加密密钥
```bash
# 使用提供的工具生成
python backend/generate_encryption_key.py

# 或使用Python命令
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

### 3. 环境变量配置
在 `.env` 文件中配置：
```bash
ENCRYPTION_KEY=your-generated-encryption-key-here
```

### 4. 权限控制
- 所有API端点都需要JWT认证
- 用户只能访问自己的API密钥
- 不同用户的密钥完全隔离

### 5. 密钥传输
- 建议使用HTTPS传输API密钥
- 密钥在传输过程中应加密
- 避免在日志中记录完整密钥

## 数据库模型

```python
class APIKey(Base):
    """API密钥表"""
    __tablename__ = "api_keys"
    
    id = Column(UUID, primary_key=True)
    user_id = Column(UUID, ForeignKey("users.id"))
    provider = Column(Enum(ServiceProvider))  # modelscope, zhipu, openai
    function_type = Column(Enum(FunctionType))  # text_generation, image_generation
    encrypted_key = Column(Text)  # 加密后的密钥
    name = Column(String(100))  # 密钥名称
    is_active = Column(Boolean, default=False)  # 是否激活
    created_at = Column(DateTime)
    updated_at = Column(DateTime)
```

## 错误处理

### 常见错误码

| 错误码 | 说明 | 解决方案 |
|--------|------|----------|
| 400 | 不支持的服务提供商或功能类型 | 检查provider和function_type参数 |
| 401 | 未认证 | 提供有效的JWT token |
| 404 | API密钥不存在 | 检查key_id是否正确 |
| 500 | 加密/解密失败 | 检查ENCRYPTION_KEY配置 |

### 错误响应示例

```json
{
  "error": {
    "code": "4002",
    "message": "不支持的服务提供商: unknown",
    "details": {
      "supported_providers": ["modelscope", "zhipu", "openai"]
    }
  },
  "request_id": "uuid"
}
```

## 测试

### 运行单元测试
```bash
# 测试加密解密功能
python backend/test_api_keys.py

# 运行完整测试套件
pytest backend/test_auth_unit.py -v
```

### 测试覆盖
- ✓ 加密/解密功能
- ✓ 密钥脱敏显示
- ✓ CRUD操作
- ✓ 激活/停用逻辑
- ✓ 权限验证

## 扩展开发

### 添加新的服务提供商

1. 在 `models.py` 中添加枚举值：
```python
class ServiceProvider(str, enum.Enum):
    MODELSCOPE = "modelscope"
    ZHIPU = "zhipu"
    OPENAI = "openai"
    NEW_PROVIDER = "new_provider"  # 新增
```

2. 实现对应的AI适配器（参考设计文档）

### 添加新的功能类型

1. 在 `models.py` 中添加枚举值：
```python
class FunctionType(str, enum.Enum):
    TEXT_GENERATION = "text_generation"
    IMAGE_GENERATION = "image_generation"
    AUDIO_GENERATION = "audio_generation"  # 新增
```

2. 更新相关的AI服务适配器

## 性能优化

### 缓存策略
- 考虑缓存解密后的密钥（注意安全性）
- 使用Redis缓存激活的密钥信息
- 减少数据库查询次数

### 批量操作
- 支持批量添加密钥
- 批量激活/停用操作
- 批量查询优化

## 监控和日志

### 日志记录
- 记录所有密钥操作（创建、激活、删除）
- 记录加密/解密失败
- 记录异常访问尝试

### 监控指标
- 密钥使用频率
- 加密/解密性能
- API调用成功率
- 错误率统计

## 相关文档

- [设计文档](../.kiro/specs/poetry-teaching-platform/design.md)
- [需求文档](../.kiro/specs/poetry-teaching-platform/requirements.md)
- [任务列表](../.kiro/specs/poetry-teaching-platform/tasks.md)
- [认证使用文档](./AUTH_USAGE.md)

## 更新日志

### v1.0.0 (2024-01-01)
- ✓ 实现加密服务（EncryptionService）
- ✓ 创建API密钥CRUD操作
- ✓ 实现添加密钥API（支持多服务商和功能类型）
- ✓ 实现激活/停用密钥API
- ✓ 实现密钥列表查询API（脱敏显示）
- ✓ 完整的单元测试
- ✓ 完整的文档
