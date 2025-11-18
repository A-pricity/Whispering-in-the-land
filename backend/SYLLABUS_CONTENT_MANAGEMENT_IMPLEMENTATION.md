# 大纲内容管理功能实施总结

## 概述

本文档总结了任务2"实现大纲内容管理后端"的实施情况，包括三个子任务的完成细节。

## 实施的功能

### 2.1 创建 PATCH 端点 `/api/v1/syllabi/{id}` 用于更新大纲内容

**实施文件**: `backend/routers/syllabus_router.py`

**功能描述**:
- 允许用户更新教学大纲的原始内容
- 验证用户所有权（只能更新自己创建的大纲）
- 对输入内容进行安全验证和清理
- 更新数据库中的 `original_content` 字段
- 返回更新后的大纲数据

**API端点**:
```
PATCH /api/v1/syllabi/{syllabus_id}
```

**请求体**:
```json
{
  "original_content": "大纲的原始内容文本"
}
```

**响应**:
```json
{
  "id": "uuid",
  "title": "大纲标题",
  "file_type": ".txt",
  "file_size": 1024,
  "analysis_status": "completed",
  "analysis_result": {},
  "original_content": "更新后的内容",
  "created_at": "2025-11-13T...",
  "message": "大纲内容已更新"
}
```

**安全特性**:
- 用户身份验证（需要Bearer token）
- 所有权验证
- XSS防护（内容清理）
- 内容长度限制（最大50000字符）

---

### 2.2 创建 POST 端点 `/api/v1/syllabi/{id}/ai-chat` 用于AI辅助对话

**实施文件**: `backend/routers/syllabus_router.py`

**功能描述**:
- 基于大纲内容提供AI辅助对话
- 使用大纲的 `original_content` 作为上下文
- 与现有AI适配器系统集成（支持ModelScope、智谱、OpenAI）
- 自动选择可用的AI服务商
- 支持失败重试机制

**API端点**:
```
POST /api/v1/syllabi/{syllabus_id}/ai-chat
```

**请求体**:
```json
{
  "message": "用户的问题或请求",
  "context": "syllabus"
}
```

**响应**:
```json
{
  "response": "AI生成的回答内容",
  "provider": "modelscope"
}
```

**工作流程**:
1. 验证用户身份和大纲所有权
2. 检查大纲是否有内容
3. 构建包含大纲上下文的提示词（最多3000字符）
4. 使用AI调度器执行任务
5. 返回AI响应和使用的服务商

**错误处理**:
- 大纲不存在或无权访问：404
- 大纲内容为空：400
- 用户未配置AI密钥：400
- AI服务失败：500

---

### 2.3 更新大纲解析逻辑以提取和存储原始内容

**实施文件**: 
- `backend/routers/syllabus_router.py` (上传端点)
- `backend/syllabus_tasks.py` (异步分析任务)

**功能描述**:
- 在文件上传时立即提取原始内容
- 如果上传时提取失败，在异步分析时再次尝试
- 将提取的内容存储到 `syllabi.original_content` 字段

**实施细节**:

1. **上传时提取** (`syllabus_router.py`):
```python
# 提取原始内容
original_content = None
try:
    from document_parsers import parse_document
    original_content = parse_document(file_path)
    logger.info(f"Extracted original content, length: {len(original_content)}")
except Exception as e:
    logger.warning(f"Failed to extract original content during upload: {e}")
    # 不阻止上传，继续创建记录

# 创建数据库记录时包含原始内容
syllabus = Syllabus(
    title=safe_filename,
    file_path=file_path,
    file_type=file_ext,
    file_size=file_size,
    user_id=current_user.id,
    analysis_status=TaskStatus.PENDING,
    original_content=original_content  # 新增
)
```

2. **异步分析时补充** (`syllabus_tasks.py`):
```python
# 如果大纲还没有存储原始内容，现在存储
if not syllabus.original_content:
    syllabus.original_content = document_content
    db.commit()
    logger.info("Stored original content in database")
```

**支持的文件格式**:
- DOCX (Microsoft Word)
- PDF
- Markdown (.md, .markdown)
- TXT (纯文本)

---

## 数据模型更新

### Schemas (`backend/schemas.py`)

新增的Pydantic模型：

1. **SyllabusContentUpdate** - 更新大纲内容请求
```python
class SyllabusContentUpdate(BaseModel):
    original_content: str = Field(..., min_length=1, max_length=50000)
```

2. **SyllabusAIChatRequest** - AI聊天请求
```python
class SyllabusAIChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000)
    context: str = Field(default="syllabus")
```

3. **SyllabusAIChatResponse** - AI聊天响应
```python
class SyllabusAIChatResponse(BaseModel):
    response: str
    provider: str
```

更新的模型：

4. **SyllabusDetailResponse** - 添加 `original_content` 字段
```python
class SyllabusDetailResponse(BaseModel):
    # ... 其他字段
    original_content: Optional[str]  # 新增
    # ...
```

### 数据库模型 (`backend/models.py`)

`Syllabus` 模型已包含 `original_content` 字段（通过迁移添加）：
```python
class Syllabus(Base):
    # ... 其他字段
    original_content = Column(Text, nullable=True)  # 已存在
    # ...
```

---

## 数据库迁移

迁移文件: `backend/alembic/versions/20251113_add_syllabus_quiz_fields.py`

已添加的字段：
```sql
ALTER TABLE syllabi ADD COLUMN original_content TEXT;
```

迁移状态：✅ 已应用

---

## 测试和验证

### 验证脚本

创建了验证脚本 `backend/verify_syllabus_content_endpoints.py`，验证：
- ✅ PATCH 端点存在且可访问
- ✅ POST AI聊天端点存在且可访问
- ✅ 所有Pydantic模型正确定义
- ✅ 数据库模型包含必要字段

### 运行验证

```bash
cd backend
python verify_syllabus_content_endpoints.py
```

结果：🎉 所有验证测试通过！

---

## API使用示例

### 1. 更新大纲内容

```bash
curl -X PATCH "http://localhost:8000/api/v1/syllabi/{syllabus_id}" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "original_content": "更新后的大纲内容..."
  }'
```

### 2. AI辅助对话

```bash
curl -X POST "http://localhost:8000/api/v1/syllabi/{syllabus_id}/ai-chat" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "message": "请帮我分析这个大纲中的诗词特点",
    "context": "syllabus"
  }'
```

### 3. 获取大纲详情（包含内容）

```bash
curl -X GET "http://localhost:8000/api/v1/syllabi/{syllabus_id}" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

---

## 安全考虑

1. **身份验证**: 所有端点都需要有效的JWT token
2. **授权**: 用户只能访问和修改自己创建的大纲
3. **输入验证**: 
   - 内容长度限制
   - XSS防护
   - 特殊字符清理
4. **错误处理**: 不暴露敏感信息的错误消息
5. **日志记录**: 记录所有操作用于审计

---

## 依赖关系

本功能依赖以下现有模块：
- `document_parsers.py` - 文档解析
- `ai_scheduler.py` - AI任务调度
- `ai_adapters.py` - AI服务适配器
- `auth.py` - 用户认证
- `security_validators.py` - 安全验证

---

## 后续工作

前端实现（任务6）需要：
1. 在 `SyllabusDetail.vue` 中添加内容编辑器
2. 实现自动保存功能
3. 添加AI聊天界面
4. 显示保存状态指示器

---

## 总结

✅ **任务2完成状态**: 100%

所有三个子任务已成功实施：
- ✅ 2.1 PATCH端点创建完成
- ✅ 2.2 AI聊天端点创建完成  
- ✅ 2.3 大纲解析逻辑更新完成

实施符合所有需求规范（需求1.1, 1.3, 1.4, 1.5），并通过了验证测试。
