# 诗词里的山河 - 应用概述（第1部分）

## 1. 应用简介

**应用名称：** 诗词里的山河

**应用定位：** AI 驱动的古诗词智能教学辅助平台

**核心价值：** 利用 AI 技术为语文教师提供古诗词教学的全流程智能化支持，从教学大纲解析、教学材料生成、练习题创建到学生学习评估，实现教学工作的自动化和智能化。

**目标用户：**
- 主要用户：中小学语文教师
- 次要用户：学生（通过教师分配的学习任务）

**技术栈：**
- 前端：Vue 3 + Element Plus + Vite
- 后端：FastAPI + Python 3.11
- 数据库：PostgreSQL
- 任务队列：Celery + Redis
- AI 服务：支持多种 AI 提供商（通义千问、智谱 AI、DeepSeek 等）

---

## 2. 已实现的核心功能

### 2.1 用户系统 ✅

**功能描述：** 完整的用户认证和授权系统

**实现细节：**
- 用户注册、登录、登出
- JWT Token 认证
- 角色权限管理（教师/学生）
- 用户资料管理
- 密码加密存储（bcrypt）

**技术实现：**
```python
# 后端
- FastAPI 路由：backend/routes/auth.py
- 用户模型：backend/models.py (User)
- 认证中间件：backend/auth.py
- 密码加密：passlib + bcrypt

# 前端
- 登录页面：frontend/src/views/Login.vue
- 注册页面：frontend/src/views/Register.vue
- 状态管理：frontend/src/stores/auth.js (Pinia)
- 路由守卫：frontend/src/router/index.js
```

**数据库表：**
- `users` - 用户基本信息
- `user_profiles` - 用户详细资料

---

### 2.2 诗词管理系统 ✅

**功能描述：** 古诗词的增删改查和分类管理

**实现细节：**
- 诗词的创建、编辑、删除
- 诗词搜索（标题、作者、内容）
- 诗词分类（学段、教材版本、学期、单元）
- 诗词详情展示
- 公开/私有诗词管理

**技术实现：**
```python
# 后端
- API 路由：backend/routes/poetry.py
- 数据模型：backend/models.py (Poetry)
- 搜索功能：SQLAlchemy 全文搜索
- 分页支持：自定义分页工具

# 前端
- 诗词列表：frontend/src/views/poetry/PoetryList.vue
- 诗词详情：frontend/src/views/poetry/PoetryDetail.vue
- 诗词编辑：frontend/src/views/poetry/PoetryEdit.vue
```

**数据库表：**
- `poetry` - 诗词主表
  - 字段：id, title, author, dynasty, content, translation, annotation
  - 分类：grade_level, textbook_version, semester, unit
  - 权限：is_public, user_id

---

### 2.3 教学大纲智能解析 ✅

**功能描述：** 自动从教学大纲文档中提取古诗词信息

**实现细节：**
- 支持多种文档格式（.docx, .pdf, .md, .txt）
- AI 自动识别和提取诗词信息
- 智能去重（避免重复添加）
- 实时进度反馈（WebSocket）
- 错误文档智能识别

**技术实现：**
```python
# 后端
- 文档解析：backend/document_parsers.py
  - DocxParser - Word 文档解析
  - PdfParser - PDF 文档解析
  - MarkdownParser - Markdown 解析
  - TextParser - 纯文本解析

- AI 提取：backend/syllabus_tasks.py
  - extract_poetry_with_ai() - AI 提取诗词
  - parse_ai_poetry_response() - 解析 AI 响应
  - save_poetry_to_database() - 保存到数据库

- 异步任务：Celery
  - analyze_syllabus - 大纲分析任务
  - 进度推送：publish_progress()
  - 完成通知：publish_completion()

# 前端
- 上传界面：frontend/src/views/syllabus/SyllabusList.vue
- 详情页面：frontend/src/views/syllabus/SyllabusDetail.vue
- WebSocket 监听：实时状态更新
```

**数据库表：**
- `syllabi` - 教学大纲
  - 字段：id, title, file_path, file_type, file_size
  - 状态：analysis_status, analysis_result
  - 内容：original_content

**AI 提示词示例：**
```
你是一个专业的古诗词提取助手。请从以下教学大纲文档中提取所有古诗词信息。

文档内容：
[文档内容]

请严格按照以下JSON格式返回提取的诗词列表：
[
  {
    "title": "诗词标题",
    "author": "作者姓名",
    "dynasty": "朝代",
    "content": "诗词完整内容",
    "grade_level": "primary/middle/high",
    "textbook_version": "教材版本"
  }
]
```

---

### 2.4 AI 教学材料生成 ✅

**功能描述：** 基于诗词自动生成多种教学材料

**支持的材料类型：**
1. **教学设计** - 完整的课堂教学方案
2. **教案** - 详细的教学步骤
3. **课件大纲** - PPT 制作参考
4. **学习指导** - 学生自学材料
5. **教学反思** - 课后总结模板

**实现细节：**
- 批量生成多种材料
- 自定义生成要求
- Markdown 格式输出
- 内容优化功能
- 历史记录管理

**技术实现：**
```python
# 后端
- API 路由：backend/routes/teaching_materials.py
- 异步任务：backend/teaching_material_tasks.py
  - generate_teaching_material() - 单个材料生成
  - generate_batch_materials() - 批量生成

- AI 调度：backend/ai_scheduler.py
  - AITaskScheduler - 多 AI 服务调度
  - 自动降级和重试
  - 负载均衡

# 前端
- 生成界面：frontend/src/views/ai/TeachingMaterialGenerate.vue
- 材料列表：frontend/src/views/ai/TeachingMaterialList.vue
- Markdown 渲染：frontend/src/components/MarkdownRenderer.vue
```

**数据库表：**
- `teaching_materials` - 教学材料
  - 字段：id, poetry_id, material_type, content
  - 关联：user_id, base_material_id（优化链）
  - 元数据：generation_params, ai_provider

---

### 2.5 智能练习题生成 ✅

**功能描述：** 自动生成多种类型的练习题

**支持的题型：**
1. **选择题** - 单选/多选
2. **填空题** - 诗句填空
3. **简答题** - 理解分析
4. **判断题** - 对错判断
5. **连线题** - 诗句配对

**实现细节：**
- 按题型和数量生成
- 自动生成答案和解析
- 难度等级控制
- 题目去重
- 批量导出

**技术实现：**
```python
# 后端
- API 路由：backend/routes/exercises.py
- 异步任务：backend/exercise_tasks.py
  - generate_exercises() - 练习题生成
  - build_exercise_prompt() - 构建提示词

- 题型处理：
  - 选择题：4个选项，1个正确答案
  - 填空题：关键词挖空
  - 简答题：开放性问题
  - 判断题：正误判断
  - 连线题：诗句匹配

# 前端
- 生成界面：frontend/src/views/ai/ExerciseGenerate.vue
- 题库管理：frontend/src/views/exercises/ExerciseList.vue
- 题目预览：frontend/src/components/ExercisePreview.vue
```

**数据库表：**
- `exercises` - 练习题
  - 字段：id, poetry_id, question_type, question, options
  - 答案：correct_answer, explanation
  - 难度：difficulty_level

### 2.6 课程设计生成 ✅

**功能描述：** 生成完整的单元或学期课程设计

**实现细节：**
- 多诗词组合设计
- 课时安排规划
- 教学目标设定
- 教学方法建议
- 评价方案设计

**技术实现：**
```python
# 后端
- API 路由：backend/routes/course_designs.py
- 异步任务：backend/course_design_tasks.py
  - generate_course_design() - 课程设计生成
  - 支持多诗词联合设计

# 前端
- 生成界面：frontend/src/views/ai/CourseDesignGenerate.vue
- 设计列表：frontend/src/views/ai/CourseDesignList.vue
```

**数据库表：**
- `course_designs` - 课程设计
  - 字段：id, title, poetry_ids, content
  - 配置：course_type, duration, target_grade

---

### 2.7 学生测验系统 ✅

**功能描述：** 学生在线答题和成绩管理

**实现细节：**
- 测验创建和发布
- 在线答题界面
- 自动评分（客观题）
- 手动评分（主观题）
- 成绩统计分析
- 错题本功能

**技术实现：**
```python
# 后端
- API 路由：backend/routes/quizzes.py
- 数据模型：
  - Quiz - 测验
  - QuizRecord - 答题记录
  - QuizAnswer - 答案记录

- 评分逻辑：backend/quiz_grading.py
  - 自动评分：选择题、填空题、判断题
  - 待评分：简答题、连线题

# 前端
- 测验列表：frontend/src/views/quizzes/QuizList.vue
- 答题界面：frontend/src/views/quizzes/QuizTaking.vue
- 成绩查看：frontend/src/views/quizzes/QuizResults.vue
- 错题本：frontend/src/views/quizzes/WrongQuestions.vue
```

**数据库表：**
- `quizzes` - 测验
- `quiz_records` - 答题记录
- `quiz_answers` - 答案详情

---

### 2.8 AI 鼓励语生成 ✅

**功能描述：** 根据学生答题情况生成个性化鼓励语

**实现细节：**
- 基于成绩生成鼓励语
- 分析答题情况
- 提供学习建议
- 情感化表达
- 缓存机制（避免重复生成）

**技术实现：**
```python
# 后端
- 异步任务：backend/encouragement_tasks.py
  - generate_encouragement() - 鼓励语生成
  - 缓存：Redis 缓存 24 小时

- 提示词设计：
  - 输入：成绩、答题情况、错题分析
  - 输出：鼓励语 + 学习建议

# 前端
- 显示位置：测验结果页面
- 组件：frontend/src/components/EncouragementCard.vue
```

---

### 2.9 成就系统 ✅

**功能描述：** 游戏化的学习激励机制

**成就类型：**
1. **学习成就** - 完成测验、答题正确
2. **进步成就** - 成绩提升、连续学习
3. **探索成就** - 学习新诗词、完成挑战
4. **社交成就** - 加入班级、帮助同学

**实现细节：**
- 自动检测成就触发
- 成就解锁通知
- 成就展示页面
- 进度追踪
- 稀有度等级

**技术实现：**
```python
# 后端
- 服务层：backend/achievement_service.py
  - AchievementService - 成就检查和解锁
  - 事件驱动：各功能完成后触发检查

- 成就定义：backend/achievement_definitions.py
  - 预定义成就列表
  - 触发条件配置
  - 奖励设置

# 前端
- 成就页面：frontend/src/views/achievements/AchievementList.vue
- 解锁动画：frontend/src/components/AchievementUnlock.vue
```

**数据库表：**
- `achievements` - 成就定义
- `user_achievements` - 用户成就记录

---

### 2.10 班级管理 ✅

**功能描述：** 教师创建和管理班级

**实现细节：**
- 班级创建和编辑
- 学生邀请（邀请码）
- 成员管理
- 班级公告
- 学习统计

**技术实现：**
```python
# 后端
- API 路由：backend/routes/classes.py
- 数据模型：
  - Class - 班级
  - ClassMember - 班级成员

# 前端
- 班级列表：frontend/src/views/classes/ClassList.vue
- 班级详情：frontend/src/views/classes/ClassDetail.vue
```

**数据库表：**
- `classes` - 班级
- `class_members` - 班级成员关系

---

### 2.11 AI 服务管理 ✅

**功能描述：** 多 AI 服务提供商统一管理

**支持的 AI 服务：**
1. **通义千问** (Qwen) - 阿里云
2. **智谱 AI** (GLM) - 智谱清言
3. **DeepSeek** - DeepSeek
4. **ModelScope** - 魔搭社区
5. **OpenAI** - GPT 系列
6. **Anthropic** - Claude 系列

**实现细节：**
- API 密钥加密存储
- 多服务商配置
- 自动降级和重试
- 负载均衡
- 使用统计

**技术实现：**
```python
# 后端
- 适配器模式：backend/ai_adapters.py
  - BaseAIAdapter - 基类
  - QwenAdapter - 通义千问
  - GLMAdapter - 智谱 AI
  - DeepSeekAdapter - DeepSeek
  - ModelScopeAdapter - ModelScope

- 调度器：backend/ai_scheduler.py
  - AITaskScheduler - 任务调度
  - execute_with_fallback() - 降级重试

- 密钥管理：backend/routes/api_keys.py
  - 加密存储：cryptography.fernet
  - 按用户和功能类型管理

# 前端
- 配置界面：frontend/src/views/settings/ApiKeySettings.vue
- 使用统计：frontend/src/views/settings/ApiUsageStats.vue
```

**数据库表：**
- `api_keys` - API 密钥
  - 字段：id, user_id, provider, function_type
  - 加密：encrypted_key
  - 状态：is_active

---

### 2.12 实时通信（WebSocket）✅

**功能描述：** 实时任务进度推送

**实现细节：**
- 任务进度实时更新
- 完成/失败通知
- 多任务并发支持
- 自动重连机制

**技术实现：**
```python
# 后端
- WebSocket 服务：backend/websocket.py
  - ConnectionManager - 连接管理
  - 用户频道：task_updates:{user_id}

- Redis 发布订阅：
  - 发布：redis_client.publish()
  - 订阅：redis_client.pubsub()

# 前端
- WebSocket 客户端：frontend/src/utils/websocket.js
  - 自动连接和重连
  - 消息类型路由
  - 事件监听器管理
```

**消息类型：**
- `task_progress` - 任务进度
- `task_completed` - 任务完成
- `task_failed` - 任务失败
- `syllabus_analysis_progress` - 大纲分析进度
- `syllabus_analysis_completed` - 大纲分析完成
- `syllabus_analysis_failed` - 大纲分析失败

---

### 2.13 数据统计和可视化 ✅

**功能描述：** 教学数据的统计和展示

**实现细节：**
- 学生学习进度统计
- 测验成绩分析
- 诗词掌握情况
- 班级整体表现
- 图表可视化

**技术实现：**
```python
# 后端
- API 路由：backend/routes/statistics.py
  - 学生统计
  - 班级统计
  - 诗词统计

# 前端
- 仪表板：frontend/src/views/Dashboard.vue
- 图表组件：ECharts
```

---

## 3. 开发中的功能

### 3.1 诗词配图生成 🚧

**功能描述：** 使用 AI 图像生成为诗词配图

**计划实现：**
- 基于诗词内容生成意境图
- 支持多种艺术风格
- 图片编辑和调整
- 图片库管理

**技术方案：**
- AI 服务：DALL-E 3, Stable Diffusion, 通义万相
- 提示词工程：诗词意境转换为图像描述
- 图片存储：本地文件系统或云存储

**开发进度：** 30%
- ✅ 需求分析完成
- ✅ 技术方案设计完成
- 🚧 API 接口开发中
- ⏳ 前端界面待开发

**相关文档：**
- `.kiro/specs/poetry-image-generation/`


### 3.2 UI/UX 增强 🚧

**功能描述：** 全面提升用户界面和体验

**计划改进：**
1. **响应式设计** - 适配移动端
2. **暗黑模式** - 护眼模式
3. **动画效果** - 页面过渡动画
4. **无障碍支持** - ARIA 标签
5. **性能优化** - 懒加载、虚拟滚动

**开发进度：** 20%
- ✅ 设计规范制定
- 🚧 组件库优化中
- ⏳ 移动端适配待开发

**相关文档：**
- `.kiro/specs/ui-ux-enhancements/`

---

### 3.3 成就系统增强 🚧

**功能描述：** 扩展成就系统功能

**计划新增：**
1. **成就分类** - 按类型分组
2. **成就链** - 连续成就
3. **隐藏成就** - 惊喜发现
4. **成就分享** - 社交功能
5. **成就商店** - 虚拟奖励

**开发进度：** 40%
- ✅ 数据模型设计
- ✅ 后端 API 开发
- 🚧 前端界面开发中
- ⏳ 测试待进行

**相关文档：**
- `.kiro/specs/achievement-system-enhancement/`

---

### 3.4 智能推荐系统 ⏳

**功能描述：** 基于学习情况的个性化推荐

**计划实现：**
1. **诗词推荐** - 根据学习历史推荐
2. **练习推荐** - 针对薄弱环节
3. **学习路径** - 个性化学习计划
4. **难度调整** - 自适应难度

**技术方案：**
- 协同过滤算法
- 内容相似度计算
- 学习曲线分析
- 知识图谱构建

**开发进度：** 10%
- ✅ 需求调研
- 🚧 算法设计中
- ⏳ 实现待开始

---

### 3.5 语音朗读功能 ⏳

**功能描述：** 诗词语音朗读和跟读

**计划实现：**
- 诗词朗读（TTS）
- 语音评测（ASR）
- 发音纠正
- 朗读录音

**技术方案：**
- TTS：阿里云语音合成
- ASR：讯飞语音识别
- 评分：发音准确度分析

**开发进度：** 5%
- ✅ 技术调研
- ⏳ 方案设计待开始

---

### 3.6 协作学习功能 ⏳

**功能描述：** 学生之间的协作学习

**计划实现：**
- 学习小组
- 讨论区
- 作品分享
- 互评功能

**开发进度：** 0%
- ⏳ 需求分析待开始

---

## 4. 技术实现方案详解

### 4.1 整体架构

```
┌─────────────────────────────────────────────────────────┐
│                      前端层 (Vue 3)                      │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌─────────┐ │
│  │ 用户界面 │  │ 状态管理 │  │ 路由管理 │  │ API调用 │ │
│  │  (Vue)   │  │ (Pinia)  │  │ (Router) │  │ (Axios) │ │
│  └──────────┘  └──────────┘  └──────────┘  └─────────┘ │
└─────────────────────────────────────────────────────────┘
                            ↕ HTTP/WebSocket
┌─────────────────────────────────────────────────────────┐
│                    API 网关层 (FastAPI)                  │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌─────────┐ │
│  │ 路由管理 │  │ 认证授权 │  │ 参数验证 │  │ 异常处理│ │
│  └──────────┘  └──────────┘  └──────────┘  └─────────┘ │
└─────────────────────────────────────────────────────────┘
                            ↕
┌─────────────────────────────────────────────────────────┐
│                      业务逻辑层                          │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌─────────┐ │
│  │ 用户服务 │  │ 诗词服务 │  │ AI服务   │  │ 测验服务│ │
│  └──────────┘  └──────────┘  └──────────┘  └─────────┘ │
└─────────────────────────────────────────────────────────┘
                            ↕
┌─────────────────────────────────────────────────────────┐
│                      数据访问层                          │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌─────────┐ │
│  │PostgreSQL│  │  Redis   │  │  Celery  │  │ 文件存储│ │
│  │  (主库)  │  │ (缓存)   │  │ (任务队列)│  │ (上传) │ │
│  └──────────┘  └──────────┘  └──────────┘  └─────────┘ │
└─────────────────────────────────────────────────────────┘
                            ↕
┌─────────────────────────────────────────────────────────┐
│                      外部服务层                          │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌─────────┐ │
│  │ 通义千问 │  │ 智谱AI   │  │ DeepSeek │  │ 其他AI  │ │
│  └──────────┘  └──────────┘  └──────────┘  └─────────┘ │
└─────────────────────────────────────────────────────────┘
```

---

### 4.2 前端技术方案

**框架选择：Vue 3**
- 原因：组合式 API、更好的 TypeScript 支持、性能优化
- 版本：Vue 3.3+

**UI 组件库：Element Plus**
- 原因：组件丰富、文档完善、中文友好
- 定制：主题色、组件样式

**状态管理：Pinia**
- 原因：Vue 3 官方推荐、更简洁的 API
- 模块：auth、user、poetry、quiz 等

**路由管理：Vue Router 4**
- 路由守卫：认证检查、权限验证
- 懒加载：按需加载页面组件

**HTTP 客户端：Axios**
- 拦截器：自动添加 Token、错误处理
- 封装：统一的 API 调用接口

**WebSocket 客户端：原生 WebSocket**
- 自动重连机制
- 消息类型路由
- 事件监听器管理

**构建工具：Vite**
- 原因：快速的开发服务器、优化的生产构建
- 插件：自动导入、组件自动注册

**代码规范：**
- ESLint - 代码检查
- Prettier - 代码格式化
- Husky - Git 钩子

---

### 4.3 后端技术方案

**Web 框架：FastAPI**
- 原因：高性能、自动文档、类型提示
- 版本：FastAPI 0.104+

**ORM：SQLAlchemy 2.0**
- 异步支持：asyncio
- 关系映射：一对多、多对多
- 查询优化：懒加载、预加载

**数据库：PostgreSQL 15**
- 原因：可靠性高、功能强大、支持 JSON
- 扩展：全文搜索、UUID

**缓存：Redis 7**
- 用途：
  - Session 存储
  - API 响应缓存
  - 任务结果缓存
  - WebSocket 消息队列

**任务队列：Celery**
- Broker：Redis
- Backend：Redis
- 用途：
  - AI 内容生成（耗时任务）
  - 大纲文档解析
  - 批量数据处理

**认证：JWT**
- 库：python-jose
- 加密：HS256 算法
- 过期：Access Token 24h, Refresh Token 7d

**密码加密：bcrypt**
- 库：passlib
- 轮次：12 rounds

**文档解析：**
- Word：python-docx
- PDF：PyPDF2
- Markdown：markdown2
- 文本：内置

**API 文档：**
- Swagger UI - 交互式文档
- ReDoc - 美观的文档

---

### 4.4 AI 服务集成方案

**适配器模式：**
```python
class BaseAIAdapter(ABC):
    @abstractmethod
    def generate_text(self, prompt, **kwargs):
        pass
    
    @abstractmethod
    def generate_image(self, prompt, **kwargs):
        pass

class QwenAdapter(BaseAIAdapter):
    def generate_text(self, prompt, **kwargs):
        # 调用通义千问 API
        pass

class GLMAdapter(BaseAIAdapter):
    def generate_text(self, prompt, **kwargs):
        # 调用智谱 AI API
        pass
```

**调度策略：**
1. **优先级调度** - 按用户配置的优先级
2. **降级重试** - 主服务失败自动切换备用
3. **负载均衡** - 轮询或随机选择
4. **熔断机制** - 服务异常时暂时跳过

**提示词工程：**
- 模板化：预定义提示词模板
- 参数化：动态插入变量
- 优化：根据 AI 特性调整
- 版本控制：提示词版本管理

---

### 4.5 数据库设计

**核心表结构：**

```sql
-- 用户表
CREATE TABLE users (
    id UUID PRIMARY KEY,
    username VARCHAR(50) UNIQUE NOT NULL,
    email VARCHAR(100) UNIQUE NOT NULL,
    hashed_password VARCHAR(255) NOT NULL,
    role VARCHAR(20) NOT NULL,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT NOW()
);

-- 诗词表
CREATE TABLE poetry (
    id UUID PRIMARY KEY,
    title VARCHAR(100) NOT NULL,
    author VARCHAR(50),
    dynasty VARCHAR(20),
    content TEXT NOT NULL,
    translation TEXT,
    annotation TEXT,
    grade_level VARCHAR(20),
    textbook_version VARCHAR(50),
    semester VARCHAR(20),
    unit VARCHAR(50),
    is_public BOOLEAN DEFAULT FALSE,
    user_id UUID REFERENCES users(id),
    created_at TIMESTAMP DEFAULT NOW()
);

-- 教学材料表
CREATE TABLE teaching_materials (
    id UUID PRIMARY KEY,
    poetry_id UUID REFERENCES poetry(id),
    user_id UUID REFERENCES users(id),
    material_type VARCHAR(50) NOT NULL,
    content TEXT NOT NULL,
    generation_params JSONB,
    ai_provider VARCHAR(50),
    base_material_id UUID REFERENCES teaching_materials(id),
    created_at TIMESTAMP DEFAULT NOW()
);

-- 练习题表
CREATE TABLE exercises (
    id UUID PRIMARY KEY,
    poetry_id UUID REFERENCES poetry(id),
    user_id UUID REFERENCES users(id),
    question_type VARCHAR(20) NOT NULL,
    question TEXT NOT NULL,
    options JSONB,
    correct_answer TEXT NOT NULL,
    explanation TEXT,
    difficulty_level VARCHAR(20),
    created_at TIMESTAMP DEFAULT NOW()
);
```

**索引优化：**
- 用户名、邮箱：唯一索引
- 诗词标题、作者：B-tree 索引
- 诗词内容：全文索引
- 外键：自动索引

**数据完整性：**
- 外键约束
- 非空约束
- 唯一约束
- 检查约束
## 4. 技术实现方案详解（续）

### 4.6 异步任务处理

**Celery 配置：**
```python
# tasks.py
from celery import Celery

celery_app = Celery(
    'tasks',
    broker='redis://localhost:6379/0',
    backend='redis://localhost:6379/0'
)

celery_app.conf.update(
    task_serializer='json',
    accept_content=['json'],
    result_serializer='json',
    timezone='Asia/Shanghai',
    enable_utc=True,
    task_track_started=True,
    task_time_limit=30 * 60,  # 30分钟超时
    worker_prefetch_multiplier=1,
    worker_max_tasks_per_child=1000
)
```

**任务类型：**
1. **AI 生成任务** - 教学材料、练习题、课程设计
2. **文档解析任务** - 大纲文档分析
3. **批量处理任务** - 批量生成、批量导入
4. **定时任务** - 数据清理、统计计算

**任务监控：**
- Flower - Celery 监控工具
- 任务状态：PENDING, STARTED, SUCCESS, FAILURE
- 进度追踪：WebSocket 实时推送

---

### 4.7 WebSocket 实时通信

**连接管理：**
```python
class ConnectionManager:
    def __init__(self):
        self.active_connections: Dict[str, WebSocket] = {}
    
    async def connect(self, user_id: str, websocket: WebSocket):
        await websocket.accept()
        self.active_connections[user_id] = websocket
    
    def disconnect(self, user_id: str):
        if user_id in self.active_connections:
            del self.active_connections[user_id]
    
    async def send_message(self, user_id: str, message: dict):
        if user_id in self.active_connections:
            await self.active_connections[user_id].send_json(message)
```

**消息格式：**
```json
{
  "type": "task_progress",
  "task_id": "uuid",
  "status": "processing",
  "progress": 50,
  "message": "正在生成教学材料..."
}
```

**Redis 发布订阅：**
```python
# 发布消息
redis_client.publish(
    f"task_updates:{user_id}",
    json.dumps(message)
)

# 订阅消息
pubsub = redis_client.pubsub()
pubsub.subscribe(f"task_updates:{user_id}")
for message in pubsub.listen():
    await websocket.send_json(message)
```

---

### 4.8 安全机制

**认证流程：**
1. 用户登录 → 验证用户名密码
2. 生成 JWT Token → Access Token + Refresh Token
3. 返回 Token → 前端存储
4. 请求携带 Token → Authorization: Bearer {token}
5. 验证 Token → 解析用户信息
6. 执行业务逻辑

**权限控制：**
```python
def require_role(role: str):
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            current_user = get_current_user()
            if current_user.role != role:
                raise HTTPException(403, "权限不足")
            return await func(*args, **kwargs)
        return wrapper
    return decorator

@router.get("/admin/users")
@require_role("teacher")
async def get_users():
    pass
```

**数据加密：**
- 密码：bcrypt 哈希
- API 密钥：Fernet 对称加密
- 敏感数据：AES 加密

**SQL 注入防护：**
- ORM 参数化查询
- 输入验证和清理
- 预编译语句

**XSS 防护：**
- 输出转义
- Content-Security-Policy
- HttpOnly Cookie

**CSRF 防护：**
- CSRF Token
- SameSite Cookie
- Referer 检查

---

### 4.9 性能优化

**数据库优化：**
1. **索引优化** - 常用查询字段建索引
2. **查询优化** - 避免 N+1 查询
3. **连接池** - 复用数据库连接
4. **分页查询** - 限制返回数据量

**缓存策略：**
1. **API 响应缓存** - Redis 缓存热点数据
2. **查询结果缓存** - 缓存复杂查询结果
3. **静态资源缓存** - CDN + 浏览器缓存
4. **AI 结果缓存** - 避免重复生成

**前端优化：**
1. **代码分割** - 路由懒加载
2. **组件懒加载** - 按需加载
3. **图片优化** - 压缩、懒加载、WebP
4. **虚拟滚动** - 大列表优化

**API 优化：**
1. **批量接口** - 减少请求次数
2. **字段过滤** - 只返回需要的字段
3. **压缩响应** - Gzip 压缩
4. **并发控制** - 限流、熔断

---

### 4.10 部署方案

**开发环境：**
```bash
# 前端
cd frontend
npm install
npm run dev

# 后端
cd backend
poetry install
poetry run uvicorn main:app --reload

# Celery
poetry run celery -A tasks worker --loglevel=info --pool=solo

# Redis
redis-server
```

**生产环境：**
```yaml
# docker-compose.yml
version: '3.8'

services:
  postgres:
    image: postgres:15
    environment:
      POSTGRES_DB: poetry_db
      POSTGRES_USER: postgres
      POSTGRES_PASSWORD: password
    volumes:
      - postgres_data:/var/lib/postgresql/data
  
  redis:
    image: redis:7
    volumes:
      - redis_data:/data
  
  backend:
    build: ./backend
    command: uvicorn main:app --host 0.0.0.0 --port 8000
    environment:
      DATABASE_URL: postgresql://postgres:password@postgres/poetry_db
      REDIS_URL: redis://redis:6379/0
    depends_on:
      - postgres
      - redis
  
  celery:
    build: ./backend
    command: celery -A tasks worker --loglevel=info
    depends_on:
      - postgres
      - redis
  
  frontend:
    build: ./frontend
    command: nginx -g 'daemon off;'
    ports:
      - "80:80"
    depends_on:
      - backend

volumes:
  postgres_data:
  redis_data:
```

**Nginx 配置：**
```nginx
server {
    listen 80;
    server_name example.com;
    
    # 前端静态文件
    location / {
        root /usr/share/nginx/html;
        try_files $uri $uri/ /index.html;
    }
    
    # API 代理
    location /api {
        proxy_pass http://backend:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
    
    # WebSocket 代理
    location /ws {
        proxy_pass http://backend:8000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
    }
}
```

---

## 5. 项目特色和创新点

### 5.1 AI 多服务商支持

**创新点：**
- 不绑定单一 AI 服务商
- 用户可自由选择和切换
- 自动降级和负载均衡
- 成本优化

**优势：**
- 避免服务商锁定
- 提高系统可用性
- 降低使用成本
- 灵活应对政策变化

---

### 5.2 教学全流程覆盖

**创新点：**
- 从大纲解析到学生测验的完整闭环
- 教师工作流程自动化
- 数据驱动的教学改进

**覆盖环节：**
1. 大纲导入 → 自动提取诗词
2. 材料生成 → AI 生成教学材料
3. 练习创建 → AI 生成练习题
4. 学生测验 → 在线答题评分
5. 数据分析 → 学习情况统计

---

### 5.3 智能文档解析

**创新点：**
- 支持多种文档格式
- AI 智能识别诗词信息
- 自动去重和分类
- 错误文档智能提示

**技术亮点：**
- 文档解析器工厂模式
- AI 提示词工程
- 结构化数据提取
- 容错处理

---

### 5.4 游戏化学习激励

**创新点：**
- 成就系统激励学习
- 进度可视化
- 社交化学习

**设计理念：**
- 即时反馈
- 目标明确
- 挑战适度
- 社交互动

---

### 5.5 实时任务反馈

**创新点：**
- WebSocket 实时推送
- 任务进度可视化
- 用户体验优化

**技术实现：**
- Redis 发布订阅
- 连接管理
- 自动重连

---

## 6. 项目亮点总结

### 6.1 技术亮点

1. **现代化技术栈** - Vue 3 + FastAPI + PostgreSQL
2. **微服务架构** - 前后端分离、任务队列
3. **AI 服务集成** - 多服务商支持、智能调度
4. **实时通信** - WebSocket 推送
5. **异步处理** - Celery 任务队列
6. **安全机制** - JWT 认证、数据加密
7. **性能优化** - 缓存、索引、懒加载

### 6.2 业务亮点

1. **教学全流程** - 覆盖教学各环节
2. **智能化** - AI 辅助教学
3. **个性化** - 因材施教
4. **游戏化** - 激励学习
5. **数据驱动** - 教学分析

### 6.3 用户价值

**对教师：**
- 减少重复劳动
- 提高教学质量
- 数据化管理
- 个性化教学

**对学生：**
- 趣味性学习
- 即时反馈
- 个性化练习
- 进步可视化

