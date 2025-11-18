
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
