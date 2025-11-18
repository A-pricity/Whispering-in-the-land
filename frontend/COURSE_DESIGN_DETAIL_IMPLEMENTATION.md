# 课程设计详情/编辑页面实现说明

## 概述

已成功实现课程设计详情/编辑页面（`CourseDesignDetail.vue`），支持查看、编辑、删除和导出功能。

## 实现的功能

### 1. 查看模式
- ✅ 显示课程标题、主题、年级等基本信息
- ✅ 显示课程要求
- ✅ 使用 MarkdownRenderer 组件渲染课程内容
- ✅ 显示创建时间和更新时间
- ✅ 提供编辑、导出、打印、删除操作按钮

### 2. 编辑模式
- ✅ 可编辑课程标题
- ✅ 可编辑课程要求
- ✅ 使用 MarkdownEditor 组件编辑课程内容（支持实时预览）
- ✅ 表单验证（标题和内容为必填项）
- ✅ 保存和取消按钮

### 3. 模式切换
- ✅ 点击"编辑"按钮进入编辑模式
- ✅ 点击"保存"按钮保存并返回查看模式
- ✅ 点击"取消"按钮确认后返回查看模式
- ✅ 支持通过路由查询参数 `?mode=edit` 直接进入编辑模式

### 4. 操作功能
- ✅ **保存**：验证表单后调用 PUT API 更新课程设计
- ✅ **取消**：确认对话框，恢复原始数据
- ✅ **删除**：确认对话框，删除后返回列表页面
- ✅ **导出**：
  - Markdown 格式 (.md)
  - 文本格式 (.txt)
  - PDF 格式 (.pdf) - 需要安装 jspdf 和 html2canvas
- ✅ **打印**：调用浏览器打印功能

## API 集成

### 使用的 API 端点
- `GET /api/v1/course-designs/:id` - 获取课程设计详情
- `PUT /api/v1/course-designs/:id` - 更新课程设计
- `DELETE /api/v1/course-designs/:id` - 删除课程设计

### 数据结构
```javascript
{
  id: UUID,
  title: String,           // 课程标题
  theme: String,           // 课程主题
  grade_level: String,     // 年级代码
  grade_level_display: String, // 年级显示名称
  requirements: String,    // 课程要求
  content: String,         // Markdown 格式的课程内容
  created_at: String,      // ISO 格式时间
  updated_at: String       // ISO 格式时间
}
```

## 组件依赖

- `MarkdownRenderer.vue` - 用于渲染 Markdown 内容
- `MarkdownEditor.vue` - 用于编辑 Markdown 内容（支持实时预览）
- Element Plus 组件库
- Vue Router

## 路由配置

路由已在 `frontend/src/router/index.js` 中配置：

```javascript
{
  path: 'course-designs/:id',
  name: 'CourseDesignDetail',
  component: () => import('@/views/ai/CourseDesignDetail.vue'),
  meta: { requiresAuth: true, roles: ['teacher', 'admin'] }
}
```

## PDF 导出功能

PDF 导出功能使用动态导入，需要安装以下依赖：

```bash
npm install jspdf html2canvas
```

如果未安装这些依赖，导出 PDF 时会显示友好的错误提示。

## 响应式设计

- ✅ 桌面端优化布局
- ✅ 移动端适配（操作按钮垂直排列）
- ✅ 打印样式优化（隐藏操作按钮）

## 用户体验优化

1. **加载状态**：显示加载动画
2. **保存状态**：保存按钮显示加载状态
3. **确认对话框**：删除和取消编辑时显示确认对话框
4. **错误处理**：API 错误时显示友好提示
5. **成功提示**：操作成功后显示提示消息
6. **自动跳转**：删除成功后自动返回列表页面

## 已更新的文件

1. `frontend/src/views/ai/CourseDesignDetail.vue` - 新建
2. `frontend/src/views/ai/CourseDesignList.vue` - 更新（修复 API 响应字段映射）

## 测试建议

1. 测试查看模式下的内容显示
2. 测试编辑模式下的表单验证
3. 测试保存功能
4. 测试取消编辑功能
5. 测试删除功能
6. 测试导出功能（Markdown、TXT）
7. 测试打印功能
8. 测试响应式布局
9. 测试路由参数 `?mode=edit`

## 注意事项

1. 后端 API 使用 `title` 字段作为课程标题，`theme` 字段作为课程主题
2. 编辑模式只允许修改 `title`、`requirements` 和 `content` 字段
3. `grade_level` 和 `theme` 在创建后不可修改
4. PDF 导出需要额外安装依赖包
