# 课程设计管理功能实现任务列表

- [x] 1. 创建课程设计列表页面





  - 创建 `frontend/src/views/ai/CourseDesignList.vue` 文件
  - 实现课程设计卡片/表格视图
  - 添加搜索和筛选功能（按主题、年级）
  - 实现分页导航
  - 添加快速操作按钮（查看、编辑、删除）
  - 添加"新建课程设计"按钮
  - _需求: 1.1, 1.2, 1.3, 1.4, 1.5_
-

- [x] 2. 创建课程设计详情/编辑页面




  - 创建 `frontend/src/views/ai/CourseDesignDetail.vue` 文件
  - 实现查看模式（显示基本信息和 Markdown 渲染内容）
  - 实现编辑模式（可编辑基本信息和 Markdown 内容）
  - 添加模式切换功能（查看/编辑）
  - 实现保存、取消、删除操作
  - _需求: 2.1, 2.2, 2.3, 3.1, 3.2, 3.3, 3.4, 3.5, 3.6, 5.1, 5.2, 5.3, 5.4, 5.5_
-

- [x] 3. 增强 Markdown 编辑器组件




  - 修改 `frontend/src/components/MarkdownEditor.vue`
  - 添加工具栏（标题、粗体、斜体、列表、链接、图片等）
  - 实现分屏预览模式（左侧编辑，右侧预览）
  - 添加全屏编辑模式
  - 实现语法高亮
  - 添加快捷键支持（Ctrl+B 粗体、Ctrl+I 斜体等）
  - _需求: 7.1, 7.2, 7.3, 7.4, 7.5_

- [x] 4. 实现自动保存草稿功能





  - 在 MarkdownEditor 组件中添加自动保存逻辑
  - 使用 localStorage 存储草稿
  - 添加防抖机制（3秒无操作后保存）
  - 页面加载时恢复草稿
  - 保存成功后清除草稿
  - _需求: 7.5_

- [x] 5. 添加路由配置





  - 修改 `frontend/src/router/index.js`
  - 添加课程设计列表路由 `/course-designs`
  - 添加课程设计详情路由 `/course-designs/:id`
  - 添加课程设计编辑路由 `/course-designs/:id/edit`
  - 配置路由权限（仅教师和管理员可访问）
  - _需求: 1.1, 2.1, 3.1_
-

- [x] 6. 扩展后端 API - 手动创建课程设计




  - 修改 `backend/routers/course_designs_router.py`
  - 添加 `POST /api/course-designs/manual` 接口
  - 实现手动创建课程设计的逻辑（不触发 AI 生成）
  - 验证必填字段（theme, grade_level, content）
  - 返回创建的课程设计数据
  - _需求: 4.1, 4.2, 4.3, 4.4, 4.5, 4.6_

- [x] 7. 扩展后端 API - 完整更新课程设计




  - 修改 `backend/routers/course_designs_router.py`
  - 扩展 `PUT /api/course-designs/:id` 接口
  - 支持更新所有字段（theme, grade_level, class_hours, objectives, key_points, content）
  - 验证数据有效性
  - 更新 updated_at 时间戳
  - _需求: 3.4, 3.5_
- [x] 8. 扩展后端 API - 搜索和筛选









- [ ] 8. 扩展后端 API - 搜索和筛选

  - 修改 `backend/routers/course_designs_router.py`
  - 扩展 `GET /api/course-designs` 接口
  - 添加搜索参数（search）- 按主题搜索
  - 添加筛选参数（grade）- 按年级筛选
  - 添加排序参数（sort, order）- 按创建时间或主题排序
  - 优化数据库查询性能
  - _需求: 1.4, 1.5_

- [x] 9. 实现导出功能 - Markdown 和 TXT




  - 在 CourseDesignDetail.vue 中添加导出功能
  - 实现导出为 Markdown 文件（.md）
  - 实现导出为纯文本文件（.txt）
  - 添加导出按钮和格式选择菜单
  - 生成文件并触发浏览器下载
  - _需求: 6.1, 6.2, 6.4, 6.5_
-

- [x] 10. 实现导出功能 - PDF




  - 在 CourseDesignDetail.vue 中添加 PDF 导出功能
  - 安装 jspdf 和 html2canvas 依赖
  - 实现将 Markdown 渲染内容转换为 PDF
  - 处理分页和样式
  - 添加到导出格式选择菜单
  - _需求: 6.3, 6.4, 6.5_
- [x] 11. 修改课程设计生成页面









- [ ] 11. 修改课程设计生成页面

  - 修改 `frontend/src/views/ai/CourseDesignGenerate.vue`
  - 移除内嵌的详情显示部分
  - 生成成功后跳转到详情页面（使用 router.push）
  - 添加"前往管理"按钮，跳转到列表页面
  - 简化历史记录部分，只显示最近 5 条
  - 更新"查看结果"按钮的跳转逻辑
  - _需求: 8.1, 8.2, 8.3, 8.4, 8.5_
-

- [x] 12. 添加导航菜单项




  - 修改 `frontend/src/components/Layout.vue`
  - 在侧边栏添加"课程设计管理"菜单项
  - 配置图标和路由链接
  - 设置权限（仅教师和管理员可见）
  - _需求: 1.1_
-

- [x] 13. 优化 UI/UX




  - 统一页面样式和布局
  - 添加加载动画和骨架屏
  - 优化移动端响应式布局
  - 添加空状态提示（无数据时）
  - 优化错误提示和成功提示
  - _需求: 所有需求_

- [x] 14. 添加数据库索引






  - 创建数据库迁移脚本
  - 为 course_designs 表添加索引（theme, grade_level, created_at）
  - 测试查询性能提升
  - _需求: 1.4, 1.5_

- [ ]* 15. 编写单元测试
  - 为 CourseDesignList.vue 编写组件测试
  - 为 CourseDesignDetail.vue 编写组件测试
  - 为 MarkdownEditor.vue 编写组件测试
  - 为后端 API 编写单元测试
  - _需求: 所有需求_

- [ ]* 16. 编写集成测试
  - 测试完整的 CRUD 流程
  - 测试 AI 生成到详情页面的跳转
  - 测试搜索和筛选功能
  - 测试导出功能
  - _需求: 所有需求_

- [x] 17. 性能优化





  - 实现列表虚拟滚动（如果需要）
  - 优化 Markdown 渲染性能
  - 添加编辑器防抖保存
  - 实现数据缓存策略
  - _需求: 所有需求_


- [x] 18. 文档更新





  - 更新用户手册，添加课程设计管理功能说明
  - 更新开发者文档，添加新组件和 API 说明
  - 添加功能演示截图
  - _需求: 所有需求_
