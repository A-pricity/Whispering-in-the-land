# 课程设计搜索和筛选功能指南

## 概述

课程设计管理模块现已支持强大的搜索、筛选和排序功能，帮助教师快速找到所需的课程设计。

## API 接口

### 获取课程设计列表

**端点:** `GET /api/v1/course-designs`

**认证:** 需要教师或管理员权限

### 查询参数

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| `grade` | string | 否 | - | 按年级筛选：`primary`（小学）、`middle`（初中）、`high`（高中） |
| `search` | string | 否 | - | 搜索关键词，在标题和主题中搜索 |
| `sort` | string | 否 | `created_at` | 排序字段：`created_at`（创建时间）或 `theme`（主题） |
| `order` | string | 否 | `desc` | 排序方向：`asc`（升序）或 `desc`（降序） |
| `limit` | integer | 否 | 50 | 返回数量限制（1-100） |
| `offset` | integer | 否 | 0 | 偏移量，用于分页 |

### 响应格式

```json
[
  {
    "id": "uuid",
    "title": "高中《唐诗中的边塞诗赏析》课程设计",
    "grade_level": "high",
    "grade_level_display": "高中",
    "theme": "唐诗中的边塞诗赏析",
    "content_preview": "# 课程设计\n\n## 教学目标\n...",
    "user_id": "uuid",
    "created_at": "2025-11-13T10:30:00"
  }
]
```

## 使用示例

### 1. 获取所有课程设计（默认排序）

按创建时间降序排列，最新的课程设计排在前面。

```bash
GET /api/v1/course-designs
```

### 2. 按年级筛选

获取所有高中课程设计：

```bash
GET /api/v1/course-designs?grade=high
```

支持的年级值：
- `primary` - 小学
- `middle` - 初中
- `high` - 高中

### 3. 按关键词搜索

搜索标题或主题中包含"唐诗"的课程设计：

```bash
GET /api/v1/course-designs?search=唐诗
```

搜索功能：
- 不区分大小写
- 同时搜索标题和主题字段
- 支持模糊匹配

### 4. 按主题排序

按主题字母顺序升序排列：

```bash
GET /api/v1/course-designs?sort=theme&order=asc
```

按主题字母顺序降序排列：

```bash
GET /api/v1/course-designs?sort=theme&order=desc
```

### 5. 按创建时间排序

按创建时间升序排列（最早的在前）：

```bash
GET /api/v1/course-designs?sort=created_at&order=asc
```

按创建时间降序排列（最新的在前，默认）：

```bash
GET /api/v1/course-designs?sort=created_at&order=desc
```

### 6. 组合查询

搜索高中的唐诗相关课程设计，按主题升序排列：

```bash
GET /api/v1/course-designs?search=唐诗&grade=high&sort=theme&order=asc
```

### 7. 分页查询

获取第一页（每页10条）：

```bash
GET /api/v1/course-designs?limit=10&offset=0
```

获取第二页（每页10条）：

```bash
GET /api/v1/course-designs?limit=10&offset=10
```

### 8. 复杂查询示例

搜索初中的诗词课程设计，按创建时间降序，每页20条：

```bash
GET /api/v1/course-designs?search=诗词&grade=middle&sort=created_at&order=desc&limit=20&offset=0
```

## 前端集成示例

### Vue 3 + Axios

```javascript
import axios from 'axios';

// 获取课程设计列表
async function getCourseDesigns(params) {
  try {
    const response = await axios.get('/api/v1/course-designs', {
      params: {
        grade: params.grade,           // 'primary', 'middle', 'high'
        search: params.search,         // 搜索关键词
        sort: params.sort,             // 'created_at', 'theme'
        order: params.order,           // 'asc', 'desc'
        limit: params.limit || 20,     // 每页数量
        offset: params.offset || 0     // 偏移量
      },
      headers: {
        'Authorization': `Bearer ${token}`
      }
    });
    return response.data;
  } catch (error) {
    console.error('获取课程设计列表失败:', error);
    throw error;
  }
}

// 使用示例
const courseDesigns = await getCourseDesigns({
  grade: 'high',
  search: '唐诗',
  sort: 'created_at',
  order: 'desc',
  limit: 20,
  offset: 0
});
```

### JavaScript Fetch API

```javascript
async function searchCourseDesigns(searchQuery, gradeLevel) {
  const params = new URLSearchParams({
    search: searchQuery,
    grade: gradeLevel,
    sort: 'created_at',
    order: 'desc'
  });
  
  const response = await fetch(`/api/v1/course-designs?${params}`, {
    headers: {
      'Authorization': `Bearer ${token}`
    }
  });
  
  if (!response.ok) {
    throw new Error('搜索失败');
  }
  
  return await response.json();
}
```

## 性能优化

### 数据库索引

为了优化查询性能，已为以下字段添加索引：

1. **单列索引**
   - `theme` - 主题字段索引，优化搜索性能
   - `grade_level` - 年级字段索引，优化筛选性能
   - `created_at` - 创建时间字段索引，优化排序性能
   - `user_id` - 用户ID字段索引，优化用户筛选

2. **复合索引**
   - `(user_id, created_at)` - 优化按用户和时间的查询
   - `(user_id, grade_level)` - 优化按用户和年级的查询

### 查询优化建议

1. **使用分页**
   - 始终使用 `limit` 和 `offset` 参数进行分页
   - 建议每页显示 10-50 条记录

2. **合理使用搜索**
   - 搜索关键词尽量具体，避免过于宽泛的搜索
   - 可以结合年级筛选缩小搜索范围

3. **缓存策略**
   - 前端可以缓存常用的查询结果
   - 使用防抖（debounce）优化搜索输入

## 错误处理

### 常见错误

1. **400 Bad Request - 无效的排序字段**
   ```json
   {
     "detail": "无效的排序字段: invalid。支持的字段: created_at, theme"
   }
   ```

2. **400 Bad Request - 无效的排序方向**
   ```json
   {
     "detail": "无效的排序方向: invalid。支持的方向: asc, desc"
   }
   ```

3. **400 Bad Request - 无效的年级**
   ```json
   {
     "detail": "无效的学段: invalid。支持的学段: primary, middle, high"
   }
   ```

4. **401 Unauthorized - 未认证**
   ```json
   {
     "detail": "Not authenticated"
   }
   ```

5. **403 Forbidden - 权限不足**
   ```json
   {
     "detail": "Permission denied"
   }
   ```

## 测试

### 运行测试脚本

```bash
cd backend
python test_course_design_search.py
```

测试脚本会验证以下功能：
- 默认排序
- 按主题搜索
- 按年级筛选
- 按主题排序
- 按创建时间排序
- 组合查询
- 分页查询
- 错误处理

### 手动测试

使用 curl 或 Postman 进行手动测试：

```bash
# 获取访问令牌
TOKEN=$(curl -X POST http://localhost:8000/api/v1/auth/login \
  -d "username=teacher&password=password" \
  | jq -r '.access_token')

# 测试搜索和筛选
curl -X GET "http://localhost:8000/api/v1/course-designs?search=唐诗&grade=high&sort=theme&order=asc" \
  -H "Authorization: Bearer $TOKEN"
```

## 数据库迁移

### 应用迁移

如果需要添加数据库索引，运行以下命令：

```bash
cd backend
alembic upgrade head
```

### 回滚迁移

如果需要回滚索引：

```bash
cd backend
alembic downgrade -1
```

## 最佳实践

1. **前端实现**
   - 使用防抖（debounce）处理搜索输入，避免频繁请求
   - 实现加载状态和骨架屏，提升用户体验
   - 缓存查询结果，减少不必要的请求

2. **性能优化**
   - 合理设置 `limit` 参数，避免一次加载过多数据
   - 使用虚拟滚动处理大量数据
   - 考虑使用服务端缓存（Redis）缓存热门查询

3. **用户体验**
   - 提供清晰的筛选和排序选项
   - 显示搜索结果数量
   - 支持保存常用的筛选条件

## 未来改进

1. **全文搜索**
   - 集成 Elasticsearch 或 PostgreSQL 全文搜索
   - 支持更复杂的搜索语法

2. **高级筛选**
   - 按创建时间范围筛选
   - 按内容长度筛选
   - 多标签筛选

3. **搜索建议**
   - 自动完成搜索建议
   - 热门搜索关键词
   - 搜索历史记录

4. **导出功能**
   - 导出搜索结果
   - 批量导出课程设计

## 相关文档

- [课程设计管理 API 文档](./COURSE_DESIGN_API.md)
- [数据库设计文档](./DATABASE_DESIGN.md)
- [性能优化指南](./PERFORMANCE_OPTIMIZATION.md)

## 支持

如有问题或建议，请联系开发团队或提交 Issue。
