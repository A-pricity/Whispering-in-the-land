# 设计文档

## 概述

本设计文档概述了为诗词里的山河古诗文AI教辅备课平台实施六项关键UI/UX增强的技术方法。这些增强功能聚焦于改进大纲管理、AI任务跟踪、用户配置文件功能、测验管理、导航可用性和响应式布局优化。

## 架构

### 系统组件

实施将涉及对以下层的修改：

1. **后端层**
   - 数据库架构更新（大纲模型）
   - 用于任务管理和头像上传的新API端点
   - 增强的测验管理端点
   - 头像的文件上传处理

2. **前端层**
   - 新的AI任务管理视图
   - 带编辑器的增强大纲详情视图
   - 头像上传组件
   - 增强的测验管理视图
   - 用于固定导航的布局组件更新
   - 用于响应式设计的全局CSS更新

3. **数据层**
   - 大纲表：添加 `original_content` 字段
   - AI任务表：已存在，需要前端集成
   - 用户表：`avatar_url` 字段已存在

## 组件和接口

### 1. 大纲展示和编辑

#### 后端组件

**数据库架构更新**
- 向 `syllabi` 表添加 `original_content` TEXT 字段
- 存储从上传文件中提取的原始文本

**API端点**
- `PATCH /api/syllabi/{id}` - 更新大纲内容
- `POST /api/syllabi/{id}/ai-chat` - 基于大纲的AI对话

#### 前端组件

**SyllabusDetail.vue 增强**
- 为 `original_content` 添加可编辑文本区域
- 集成 MarkdownEditor 组件以进行富文本编辑
- 添加带自动保存功能的保存按钮
- 添加AI聊天界面部分

**AI聊天界面**
- 聊天输入框
- 消息历史显示
- 显示正在使用大纲的上下文指示器

### 2. AI任务进度跟踪

#### 后端组件

**API端点**
- `GET /api/ai-tasks` - 列出用户的AI任务（带分页）
- `GET /api/ai-tasks/{id}` - 获取特定任务详情
- `DELETE /api/ai-tasks/{id}` - 删除已完成/失败的任务

**WebSocket事件**
- 已实现：`task_update` 事件
- 确保所有AI生成任务发出进度更新

#### 前端组件

**新视图：AITaskManager.vue**
- 带状态指示器的任务列表
- 通过WebSocket实时进度更新
- 按状态筛选（全部、排队中、处理中、已完成、失败）
- 任务结果预览和导航
- 删除已完成的任务

**导航集成**
- 在AI生成子菜单下添加"任务中心"菜单项
- 显示活动任务数量的徽章

**任务卡片组件**
- 任务类型图标和标签
- 进度条
- 状态徽章
- 创建/完成时间戳
- 操作按钮（查看结果、重试、删除）

### 3. 头像上传功能

#### 后端组件

**API端点**
- `POST /api/users/avatar` - 上传头像图片
- `DELETE /api/users/avatar` - 删除头像

**文件处理**
- 接受JPEG、PNG、GIF格式
- 验证文件大小（最大5MB）
- 使用Pillow调整大小为200x200px
- 存储在 `uploads/avatars/` 目录
- 使用UUID生成唯一文件名

#### 前端组件

**Profile.vue 增强**
- 带预览的头像上传组件
- 拖放支持
- 图像裁剪界面（可选）
- 默认头像占位符

**Layout.vue 更新**
- 在导航栏中显示用户头像
- 如果没有头像则回退到默认图标

### 4. 测验管理系统

#### 后端组件

**数据库架构更新**
- 向 `quizzes` 表添加 `description` TEXT 字段
- 添加 `status` ENUM 字段：'draft'、'published'、'archived'
- 添加 `published_at` DATETIME 字段

**API端点**
- `POST /api/quizzes/from-exercises` - 从选定的练习题创建测验
- `POST /api/quizzes/import` - 从文件导入练习题
- `GET /api/quizzes` - 列出测验（带筛选）
- `GET /api/quizzes/{id}` - 获取测验详情（带练习题）
- `PATCH /api/quizzes/{id}` - 更新测验详情
- `DELETE /api/quizzes/{id}` - 删除测验（仅草稿）
- `POST /api/quizzes/{id}/publish` - 发布测验
- `POST /api/quizzes/{id}/unpublish` - 取消发布测验

#### Frontend Components

**QuizCreate.vue Redesign**
- Step 1: Basic info (title, description, time limit)
- Step 2: Select exercises
  - Exercise library browser with filters
  - Multi-select with checkboxes
  - Preview selected exercises
  - Import from CSV/JSON file
- Step 3: Review and save as draft

**New View: QuizManagement.vue**
- Quiz list table with columns:
  - Title
  - Status (draft/published)
  - Exercise count
  - Created date
  - Actions
- Filter by status
- Search by title
- Bulk actions

**New View: QuizEditor.vue**
- Edit quiz metadata
- Reorder exercises (drag-and-drop)
- Add/remove exercises
- Preview quiz
- Publish/unpublish toggle

**Exercise Selection Component**
- Filterable exercise list
- Group by question type
- Difficulty indicator
- Preview on hover
- Batch selection

### 5. Fixed Navigation and Footer Updates

#### Frontend Components

**Layout.vue CSS Updates**
- Add `position: fixed` to `.layout-header`
- Set `top: 0`, `left: 0`, `right: 0`
- Add `z-index: 1000`
- Add `padding-top: 60px` to `.layout-main` to compensate

**Footer Update**
- Change copyright year from 2024 to 2025
- Simple text replacement

### 6. Responsive Layout Optimization

#### Frontend Components

**Global CSS Updates (style.css)**
- Define CSS variables for consistent spacing
- Set max-width for content containers
- Implement responsive breakpoints:
  - Mobile: 320px - 767px
  - Tablet: 768px - 1023px
  - Desktop: 1024px+

**Layout.vue Responsive Enhancements**
- Align header and main content widths
- Use consistent max-width (1400px)
- Reduce padding on mobile devices
- Implement hamburger menu for mobile navigation

**Responsive Grid System**
- Use CSS Grid with auto-fit
- Adjust column count based on viewport:
  - Mobile: 1 column
  - Tablet: 2 columns
  - Desktop: 3-4 columns

**Touch Target Optimization**
- Ensure buttons are at least 44x44px on mobile
- Increase spacing between interactive elements
- Use larger font sizes on mobile

## Data Models

### Database Schema Changes

```sql
-- Syllabus table update
ALTER TABLE syllabi ADD COLUMN original_content TEXT;

-- Quiz table updates
ALTER TABLE quizzes ADD COLUMN description TEXT;
ALTER TABLE quizzes ADD COLUMN status VARCHAR(20) DEFAULT 'draft';
ALTER TABLE quizzes ADD COLUMN published_at TIMESTAMP;
CREATE INDEX idx_quizzes_status ON quizzes(status);
```

### API Request/Response Schemas

**Syllabus Update Request**
```json
{
  "original_content": "string"
}
```

**AI Chat Request**
```json
{
  "message": "string",
  "context": "syllabus"
}
```

**AI Task Response**
```json
{
  "id": "uuid",
  "task_type": "string",
  "status": "pending|processing|completed|failed",
  "progress": 0-100,
  "input_data": {},
  "result_data": {},
  "error_message": "string",
  "created_at": "datetime",
  "completed_at": "datetime"
}
```

**Quiz Create from Exercises Request**
```json
{
  "title": "string",
  "description": "string",
  "poetry_id": "uuid",
  "exercise_ids": ["uuid"],
  "time_limit": 30
}
```

**Quiz Import Request**
```json
{
  "title": "string",
  "poetry_id": "uuid",
  "file": "multipart/form-data",
  "time_limit": 30
}
```

## Error Handling

### Backend Error Scenarios

1. **Syllabus Content Update**
   - 404: Syllabus not found
   - 403: User not authorized
   - 400: Invalid content format

2. **Avatar Upload**
   - 400: Invalid file format
   - 413: File too large
   - 500: File processing error

3. **Quiz Management**
   - 400: Cannot delete published quiz
   - 404: Quiz not found
   - 409: Cannot edit published quiz without unpublishing

### Frontend Error Handling

- Display user-friendly error messages using ElMessage
- Implement retry mechanisms for failed uploads
- Show validation errors inline in forms
- Provide fallback UI for failed data loads

## Testing Strategy

### Unit Tests

1. **Backend**
   - Test syllabus content update endpoint
   - Test avatar upload and resize logic
   - Test quiz CRUD operations
   - Test quiz status transitions

2. **Frontend**
   - Test AI task list component rendering
   - Test avatar upload component
   - Test quiz editor drag-and-drop
   - Test responsive layout breakpoints

### Integration Tests

1. **AI Task Flow**
   - Create task → Monitor progress → View result
   - Multiple concurrent tasks

2. **Quiz Management Flow**
   - Create draft → Add exercises → Publish → Take quiz

3. **Syllabus Editing Flow**
   - Upload → View content → Edit → Save → AI chat

### Manual Testing

1. **Responsive Design**
   - Test on Chrome, Firefox, Safari, Edge
   - Test on mobile devices (iOS, Android)
   - Test on tablets
   - Verify touch targets on mobile

2. **Navigation**
   - Verify fixed header stays in place
   - Test navigation on all pages
   - Verify no content overlap

3. **Avatar Upload**
   - Test different image formats
   - Test file size limits
   - Verify image quality after resize

## Implementation Notes

### Performance Considerations

1. **Avatar Upload**
   - Implement client-side image compression before upload
   - Use lazy loading for avatar images
   - Cache avatar URLs

2. **AI Task List**
   - Implement pagination (20 tasks per page)
   - Use virtual scrolling for large lists
   - Debounce WebSocket updates

3. **Quiz Editor**
   - Lazy load exercise list
   - Implement search debouncing
   - Cache exercise data

### Security Considerations

1. **File Upload**
   - Validate file types on both client and server
   - Sanitize filenames
   - Store files outside web root
   - Implement rate limiting

2. **Content Editing**
   - Sanitize user input to prevent XSS
   - Validate content length limits
   - Implement CSRF protection

3. **Quiz Management**
   - Verify user ownership before edit/delete
   - Prevent unauthorized quiz access
   - Validate exercise IDs exist

### Accessibility

1. **Keyboard Navigation**
   - Ensure all interactive elements are keyboard accessible
   - Implement proper tab order
   - Add keyboard shortcuts for common actions

2. **Screen Readers**
   - Add ARIA labels to icons
   - Provide alt text for images
   - Use semantic HTML

3. **Color Contrast**
   - Ensure WCAG AA compliance
   - Don't rely solely on color for information
   - Provide text alternatives

## Migration Plan

### Database Migration

1. Create Alembic migration script
2. Add new columns with default values
3. Backfill existing data if needed
4. Create indexes for performance

### Deployment Strategy

1. Deploy backend changes first
2. Run database migrations
3. Deploy frontend changes
4. Monitor for errors
5. Rollback plan: revert frontend, then backend

### Backward Compatibility

- New fields are optional (nullable)
- Existing API endpoints remain unchanged
- New endpoints use versioned URLs if needed
- Graceful degradation for missing features
