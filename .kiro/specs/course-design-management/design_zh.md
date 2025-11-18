# 课程设计管理功能设计文档

## 概述

本设计文档描述了课程设计管理功能的技术实现方案，包括独立的管理页面、Markdown 渲染、完整的 CRUD 操作以及与现有 AI 生成功能的集成。

## 架构

### 系统架构图

```
┌─────────────────────────────────────────────────────────────┐
│                      前端应用层                              │
├─────────────────────────────────────────────────────────────┤
│  CourseDesignList.vue  │  CourseDesignDetail.vue            │
│  (列表管理页面)         │  (详情/编辑页面)                   │
│                        │                                     │
│  CourseDesignGenerate.vue (AI生成页面 - 已存在)             │
├─────────────────────────────────────────────────────────────┤
│              组件层                                          │
├─────────────────────────────────────────────────────────────┤
│  MarkdownEditor.vue    │  MarkdownRenderer.vue              │
│  (已存在，需增强)       │  (已存在)                          │
├─────────────────────────────────────────────────────────────┤
│              API 层                                          │
├─────────────────────────────────────────────────────────────┤
│  /api/course-designs (GET, POST, PUT, DELETE)               │
├─────────────────────────────────────────────────────────────┤
│              后端服务层                                       │
├─────────────────────────────────────────────────────────────┤
│  course_designs_router.py (已存在)                          │
│  course_design_service.py (需要扩展)                        │
├─────────────────────────────────────────────────────────────┤
│              数据层                                          │
├─────────────────────────────────────────────────────────────┤
│  CourseDesign Model (已存在)                                │
│  PostgreSQL 数据库                                           │
└─────────────────────────────────────────────────────────────┘
```

## 组件和接口

### 1. 前端页面组件

#### 1.1 CourseDesignList.vue（新建）

**功能：** 课程设计列表管理页面

**主要功能：**
- 显示所有课程设计的卡片/表格视图
- 搜索和筛选功能
- 分页导航
- 快速操作按钮（查看、编辑、删除）
- 新建课程设计按钮

**状态管理：**
```javascript
{
  courseDesigns: [],      // 课程设计列表
  loading: false,         // 加载状态
  page: 1,               // 当前页码
  pageSize: 12,          // 每页数量
  total: 0,              // 总数
  searchQuery: '',       // 搜索关键词
  gradeFilter: '',       // 年级筛选
  sortBy: 'created_at',  // 排序字段
  sortOrder: 'desc'      // 排序方向
}
```

**API 调用：**
- `GET /api/course-designs?page=1&limit=12&search=xxx&grade=xxx&sort=xxx`

#### 1.2 CourseDesignDetail.vue（新建）

**功能：** 课程设计详情和编辑页面

**模式：**
- **查看模式：** 显示 Markdown 渲染后的内容
- **编辑模式：** 显示 Markdown 编辑器

**主要功能：**
- 显示课程设计基本信息
- Markdown 内容渲染/编辑
- 保存、取消、删除操作
- 导出功能（Markdown、TXT、PDF）
- 打印功能

**状态管理：**
```javascript
{
  courseDesign: null,     // 课程设计数据
  editMode: false,        // 编辑模式
  loading: false,         // 加载状态
  saving: false,          // 保存状态
  originalContent: '',    // 原始内容（用于取消）
}
```

**API 调用：**
- `GET /api/course-designs/:id`
- `PUT /api/course-designs/:id`
- `DELETE /api/course-designs/:id`

#### 1.3 CourseDesignGenerate.vue（修改）

**需要的修改：**
1. 移除内嵌的详情显示部分
2. 生成成功后跳转到详情页面
3. 添加"前往管理"按钮
4. 简化历史记录部分，只显示最近 5 条

### 2. 共享组件

#### 2.1 MarkdownEditor.vue（增强）

**当前状态：** 已存在基础版本

**需要增强的功能：**
- 工具栏（标题、粗体、斜体、列表、链接、图片等）
- 分屏预览模式
- 全屏编辑模式
- 自动保存草稿
- 语法高亮
- 快捷键支持

**Props：**
```javascript
{
  modelValue: String,     // v-model 绑定
  height: String,         // 编辑器高度
  toolbar: Boolean,       // 是否显示工具栏
  preview: Boolean,       // 是否显示预览
  autosave: Boolean,      // 是否自动保存
  placeholder: String     // 占位符
}
```

**Events：**
```javascript
{
  'update:modelValue': (value) => {},  // 内容更新
  'save': (value) => {},               // 保存事件
  'autosave': (value) => {}            // 自动保存事件
}
```

#### 2.2 MarkdownRenderer.vue（已存在）

**当前状态：** 已存在，功能完善

**使用场景：**
- 课程设计详情页面的内容显示
- 预览模式

### 3. 路由配置

**新增路由：**

```javascript
{
  path: 'course-designs',
  name: 'CourseDesignList',
  component: () => import('@/views/ai/CourseDesignList.vue'),
  meta: { requiresAuth: true, roles: ['teacher', 'admin'] }
},
{
  path: 'course-designs/:id',
  name: 'CourseDesignDetail',
  component: () => import('@/views/ai/CourseDesignDetail.vue'),
  meta: { requiresAuth: true, roles: ['teacher', 'admin'] }
},
{
  path: 'course-designs/:id/edit',
  name: 'CourseDesignEdit',
  component: () => import('@/views/ai/CourseDesignDetail.vue'),
  meta: { requiresAuth: true, roles: ['teacher', 'admin'] },
  props: { editMode: true }
}
```

**修改现有路由：**
- `ai/course-designs` 保持不变，用于 AI 生成

## 数据模型

### CourseDesign（已存在）

```python
class CourseDesign(Base):
    __tablename__ = "course_designs"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    theme = Column(String(200), nullable=False)
    grade_level = Column(String(50), nullable=False)
    class_hours = Column(Integer, default=2)
    objectives = Column(Text)
    key_points = Column(Text)
    custom_requirements = Column(Text)
    content = Column(Text, nullable=False)  # Markdown 格式
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # 关系
    user = relationship("User", back_populates="course_designs")
```

**注意：** 数据模型已存在，无需修改

## API 接口

### 现有接口（已实现）

1. **创建课程设计（AI 生成）**
   - `POST /api/course-designs`
   - 请求体：`{ theme, grade_level, class_hours, objectives, key_points, custom_requirements }`
   - 响应：`{ task_id }`

2. **获取课程设计列表**
   - `GET /api/course-designs?page=1&limit=10`
   - 响应：`{ items: [], total: 0 }`

3. **获取单个课程设计**
   - `GET /api/course-designs/:id`
   - 响应：`{ id, theme, content, ... }`

4. **更新课程设计**
   - `PUT /api/course-designs/:id`
   - 请求体：`{ content }`
   - 响应：`{ message: "success" }`

5. **删除课程设计**
   - `DELETE /api/course-designs/:id`
   - 响应：`{ message: "success" }`

### 需要扩展的接口

1. **创建课程设计（手动创建）**
   - `POST /api/course-designs/manual`
   - 请求体：`{ theme, grade_level, class_hours, objectives, key_points, content }`
   - 响应：`{ id, theme, content, ... }`

2. **更新课程设计（完整更新）**
   - `PUT /api/course-designs/:id`
   - 请求体：`{ theme, grade_level, class_hours, objectives, key_points, content }`
   - 响应：`{ id, theme, content, ... }`

3. **搜索和筛选**
   - `GET /api/course-designs?search=xxx&grade=xxx&sort=xxx&order=xxx`
   - 响应：`{ items: [], total: 0 }`

## 错误处理

### 前端错误处理

1. **网络错误**
   - 显示友好的错误提示
   - 提供重试按钮

2. **权限错误**
   - 显示权限不足提示
   - 重定向到登录页面

3. **数据验证错误**
   - 在表单中显示具体的验证错误
   - 高亮显示错误字段

### 后端错误处理

1. **404 Not Found**
   - 课程设计不存在
   - 返回：`{ detail: "Course design not found" }`

2. **403 Forbidden**
   - 用户无权访问该课程设计
   - 返回：`{ detail: "Permission denied" }`

3. **400 Bad Request**
   - 数据验证失败
   - 返回：`{ detail: "Validation error", errors: {...} }`

## 测试策略

### 单元测试

1. **组件测试**
   - CourseDesignList.vue 的渲染和交互
   - CourseDesignDetail.vue 的查看/编辑模式切换
   - MarkdownEditor.vue 的编辑功能

2. **API 测试**
   - 课程设计 CRUD 操作
   - 搜索和筛选功能
   - 权限验证

### 集成测试

1. **端到端流程**
   - 创建 → 查看 → 编辑 → 删除
   - AI 生成 → 跳转详情 → 编辑
   - 搜索 → 筛选 → 查看

2. **Markdown 渲染**
   - 各种 Markdown 语法的正确渲染
   - 编辑器和预览的同步

### 用户验收测试

1. **功能完整性**
   - 所有 CRUD 操作正常工作
   - Markdown 渲染正确
   - 导出功能正常

2. **用户体验**
   - 页面加载速度
   - 交互流畅度
   - 错误提示清晰

## 性能优化

### 前端优化

1. **列表分页**
   - 使用虚拟滚动（如果列表很长）
   - 懒加载图片

2. **Markdown 渲染**
   - 使用 Web Worker 进行渲染
   - 缓存渲染结果

3. **编辑器优化**
   - 防抖保存
   - 增量更新

### 后端优化

1. **数据库查询**
   - 添加索引（theme, grade_level, created_at）
   - 使用分页查询

2. **缓存策略**
   - 缓存常用的课程设计列表
   - 缓存 Markdown 渲染结果

## 安全考虑

1. **权限控制**
   - 用户只能访问自己的课程设计
   - 管理员可以访问所有课程设计

2. **输入验证**
   - 前端和后端都进行数据验证
   - 防止 XSS 攻击（Markdown 内容过滤）

3. **SQL 注入防护**
   - 使用 ORM 参数化查询
   - 不直接拼接 SQL

## 部署考虑

1. **数据库迁移**
   - 无需修改现有表结构
   - 可能需要添加索引

2. **前端构建**
   - 新增页面会增加打包体积
   - 考虑代码分割

3. **向后兼容**
   - 保持现有 API 接口不变
   - 新增接口使用新的路径

## 依赖项

### 前端依赖

1. **Markdown 编辑器**
   - 选项 1：`@toast-ui/vue-editor`（功能强大）
   - 选项 2：`v-md-editor`（轻量级）
   - **推荐：** `v-md-editor`（已在项目中使用）

2. **Markdown 渲染器**
   - `marked`（已在项目中使用）
   - `highlight.js`（代码高亮）

3. **PDF 导出**
   - `jspdf`
   - `html2canvas`

### 后端依赖

- 无新增依赖，使用现有的 FastAPI 和 SQLAlchemy

## 实现优先级

### 第一阶段（核心功能）

1. 创建 CourseDesignList.vue 页面
2. 创建 CourseDesignDetail.vue 页面
3. 增强 MarkdownEditor.vue 组件
4. 添加路由配置
5. 扩展后端 API（手动创建、完整更新）

### 第二阶段（增强功能）

1. 搜索和筛选功能
2. 导出功能（Markdown、TXT）
3. 自动保存草稿
4. 优化 UI/UX

### 第三阶段（高级功能）

1. PDF 导出
2. 打印功能
3. 模板功能
4. 批量操作

## 技术栈总结

**前端：**
- Vue 3 + Composition API
- Element Plus（UI 组件库）
- Vue Router（路由）
- Pinia（状态管理）
- v-md-editor（Markdown 编辑器）
- marked（Markdown 渲染）

**后端：**
- FastAPI
- SQLAlchemy
- PostgreSQL
- Pydantic（数据验证）

**工具：**
- Vite（构建工具）
- ESLint（代码检查）
