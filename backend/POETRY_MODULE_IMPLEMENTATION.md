# 诗词库管理模块实现说明

## 概述

本文档描述诗词库管理模块（Task 7）的实现细节。该模块提供完整的诗词CRUD操作和强大的检索功能。

## 实现的功能

### 7.1 诗词CRUD操作

#### 1. 创建诗词 (POST /api/v1/poetry)
- 手动添加新诗词到个人诗词库
- 支持字段：标题、作者、朝代、内容、翻译、注释、学段、教材版本
- 自动关联到当前用户
- 数据验证和错误处理

#### 2. 获取诗词详情 (GET /api/v1/poetry/{poetry_id})
- 查询指定诗词的完整信息
- 数据隔离：用户只能访问自己的诗词
- 返回404如果诗词不存在或无权访问

#### 3. 更新诗词 (PUT /api/v1/poetry/{poetry_id})
- 更新诗词的任意字段
- 支持部分更新（仅更新提供的字段）
- 数据隔离：用户只能更新自己的诗词
- 自动更新updated_at时间戳

#### 4. 删除诗词 (DELETE /api/v1/poetry/{poetry_id})
- 删除指定诗词
- 级联删除关联的教学材料和练习题
- 数据隔离：用户只能删除自己的诗词
- 返回确认消息

#### 5. 获取诗词关联资源 (GET /api/v1/poetry/{poetry_id}/resources)
- 查询诗词关联的所有教学材料
- 查询诗词关联的所有练习题
- 返回完整的资源列表
- 数据隔离保护

### 7.2 诗词检索功能

#### 诗词列表查询 (GET /api/v1/poetry)

**支持的查询参数：**

1. **search** (可选)
   - 模糊搜索关键词
   - 在标题、作者、朝代中匹配
   - 不区分大小写

2. **grade_level** (可选)
   - 按学段筛选
   - 可选值：primary（小学）、middle（初中）、high（高中）

3. **textbook_version** (可选)
   - 按教材版本筛选
   - 支持模糊匹配

4. **author** (可选)
   - 按作者筛选
   - 支持模糊匹配

5. **dynasty** (可选)
   - 按朝代筛选
   - 支持模糊匹配

6. **my_poetry_only** (默认: true)
   - true: 仅查看自己的诗词
   - false: 查看所有诗词（如果有权限）

7. **page** (默认: 1)
   - 页码，从1开始

8. **page_size** (默认: 20)
   - 每页数量，范围1-100

**返回格式：**
```json
{
  "items": [...],
  "total": 100,
  "page": 1,
  "page_size": 20,
  "pages": 5
}
```

## 数据隔离机制

所有诗词操作都实现了严格的数据隔离：

1. **创建**: 自动关联到当前用户
2. **查询**: 只能查询自己的诗词（除非是管理员）
3. **更新**: 只能更新自己的诗词
4. **删除**: 只能删除自己的诗词

## API端点总结

| 方法 | 路径 | 功能 | 权限 |
|------|------|------|------|
| POST | /api/v1/poetry | 创建诗词 | 认证用户 |
| GET | /api/v1/poetry | 诗词列表/搜索 | 认证用户 |
| GET | /api/v1/poetry/{id} | 诗词详情 | 所有者 |
| PUT | /api/v1/poetry/{id} | 更新诗词 | 所有者 |
| DELETE | /api/v1/poetry/{id} | 删除诗词 | 所有者 |
| GET | /api/v1/poetry/{id}/resources | 关联资源 | 所有者 |

## 使用示例

### 1. 创建诗词
```bash
curl -X POST "http://localhost:8000/api/v1/poetry" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "title": "静夜思",
    "author": "李白",
    "dynasty": "唐",
    "content": "床前明月光，疑是地上霜。举头望明月，低头思故乡。",
    "grade_level": "primary",
    "textbook_version": "人教版"
  }'
```

### 2. 搜索诗词
```bash
# 搜索李白的诗
curl "http://localhost:8000/api/v1/poetry?search=李白&page=1&page_size=20" \
  -H "Authorization: Bearer YOUR_TOKEN"

# 按学段筛选
curl "http://localhost:8000/api/v1/poetry?grade_level=primary" \
  -H "Authorization: Bearer YOUR_TOKEN"

# 组合查询
curl "http://localhost:8000/api/v1/poetry?author=李白&dynasty=唐&grade_level=middle" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

### 3. 更新诗词
```bash
curl -X PUT "http://localhost:8000/api/v1/poetry/{poetry_id}" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "translation": "床前的月光如同地上的霜...",
    "annotation": "这是一首思乡诗..."
  }'
```

### 4. 删除诗词
```bash
curl -X DELETE "http://localhost:8000/api/v1/poetry/{poetry_id}" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

### 5. 获取关联资源
```bash
curl "http://localhost:8000/api/v1/poetry/{poetry_id}/resources" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

## 技术实现细节

### 数据库查询优化
- 使用索引：title, author, grade_level, user_id
- 分页查询避免全表扫描
- 使用 `ilike` 实现不区分大小写的模糊搜索

### 错误处理
- 404: 资源不存在或无权访问
- 400: 输入验证失败
- 500: 服务器内部错误
- 所有错误都有详细的错误消息

### 日志记录
- 记录所有CRUD操作
- 包含用户信息和操作结果
- 便于审计和问题排查

## 需求覆盖

本实现完全覆盖以下需求：

- **需求 12.1-12.5**: 诗词CRUD操作
- **需求 13.1-13.5**: 诗词检索功能

## 测试建议

1. **单元测试**
   - 测试每个CRUD操作
   - 测试数据隔离机制
   - 测试搜索和筛选功能

2. **集成测试**
   - 测试完整的诗词管理流程
   - 测试级联删除功能
   - 测试分页和排序

3. **性能测试**
   - 测试大量数据下的查询性能
   - 测试并发操作

## 后续扩展

可以考虑的功能扩展：

1. 批量导入诗词
2. 诗词导出功能（CSV/Excel）
3. 诗词收藏和标签功能
4. 诗词分享功能
5. 全文搜索（使用PostgreSQL的全文搜索功能）
6. 诗词推荐算法

## 相关文件

- `backend/routers/poetry_router.py` - 诗词路由实现
- `backend/models.py` - Poetry数据模型
- `backend/schemas.py` - Pydantic模式定义
- `backend/main.py` - 路由注册
