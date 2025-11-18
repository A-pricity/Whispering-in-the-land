# API密钥管理 - 快速开始指南

## 5分钟快速上手

### 1. 配置加密密钥

```bash
# 生成加密密钥
python backend/generate_encryption_key.py

# 将输出的密钥添加到 .env 文件
ENCRYPTION_KEY=your-generated-key-here
```

### 2. 启动应用

```bash
# 启动FastAPI应用
python backend/main.py

# 或使用uvicorn
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

### 3. 获取访问令牌

```bash
# 注册用户
curl -X POST http://localhost:8000/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{
    "username": "teacher1",
    "email": "teacher1@example.com",
    "password": "password123",
    "role": "teacher"
  }'

# 登录获取token
curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "username": "teacher1",
    "password": "password123"
  }'

# 保存返回的 access_token
```

### 4. 管理API密钥

#### 添加密钥
```bash
curl -X POST http://localhost:8000/api/v1/api-keys \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "provider": "modelscope",
    "function_type": "text_generation",
    "api_key": "your-modelscope-api-key",
    "name": "魔搭文本生成"
  }'
```

#### 查看所有密钥
```bash
curl -X GET http://localhost:8000/api/v1/api-keys \
  -H "Authorization: Bearer YOUR_TOKEN"
```

#### 激活密钥
```bash
curl -X PUT http://localhost:8000/api/v1/api-keys/{key_id}/activate \
  -H "Authorization: Bearer YOUR_TOKEN"
```

#### 删除密钥
```bash
curl -X DELETE http://localhost:8000/api/v1/api-keys/{key_id} \
  -H "Authorization: Bearer YOUR_TOKEN"
```

## 支持的服务商

| 服务商 | 代码 | 说明 |
|--------|------|------|
| 魔搭 | `modelscope` | ModelScope平台 |
| 智谱 | `zhipu` | 智谱AI |
| OpenAI | `openai` | OpenAI API |

## 支持的功能类型

| 功能 | 代码 | 说明 |
|------|------|------|
| 文本生成 | `text_generation` | AI文本生成 |
| 图像生成 | `image_generation` | AI图像生成 |

## 常见问题

### Q: 如何生成加密密钥？
```bash
python backend/generate_encryption_key.py
```

### Q: 密钥如何脱敏显示？
- 长度 ≤ 8: `***`
- 长度 > 8: `前4位***后4位`
- 例如: `sk-1234567890abcdef` → `sk-1***cdef`

### Q: 如何激活密钥？
每个功能类型只能有一个激活的密钥。激活新密钥时，同功能类型的其他密钥会自动停用。

### Q: 密钥存储安全吗？
是的，密钥使用Fernet对称加密算法加密后存储在数据库中。

## API文档

访问 http://localhost:8000/docs 查看完整的交互式API文档。

## 更多信息

- 完整文档: [API_KEY_MANAGEMENT.md](./API_KEY_MANAGEMENT.md)
- 实施总结: [TASK_03_IMPLEMENTATION_SUMMARY.md](./TASK_03_IMPLEMENTATION_SUMMARY.md)
- 认证文档: [AUTH_USAGE.md](./AUTH_USAGE.md)
