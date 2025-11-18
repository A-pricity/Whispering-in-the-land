# 开发者指南

## 目录

1. [项目概述](#项目概述)
2. [系统架构](#系统架构)
3. [技术栈](#技术栈)
4. [开发环境搭建](#开发环境搭建)
5. [项目结构](#项目结构)
6. [核心模块说明](#核心模块说明)
7. [开发规范](#开发规范)
8. [API设计规范](#api设计规范)
9. [数据库设计](#数据库设计)
10. [测试指南](#测试指南)
11. [部署指南](#部署指南)
12. [常见问题](#常见问题)

---

## 项目概述

### 项目简介

诗词里的山河古诗文AI教辅备课平台是一个面向古诗文教师的AI辅助备课与教学平台。平台通过AI技术帮助教师：
- 自动分析教学大纲并提取诗词
- 生成教学材料和练习题
- 管理班级和监控学生学情
- 提供在线测验和智能批改
- 维护错题本和成就系统

### 核心功能

**教师端**
- 班级管理（创建、邀请、学情监控）
- 教学大纲上传与智能分析
- 诗词库管理（CRUD、检索）
- AI内容生成（教学材料、练习题、课程设计）
- 学生学情监控与数据分析

**学生端**
- 加入班级
- 在线练习与测验
- 智能批改与成绩查看
- 错题本管理
- 成就系统

**管理端**
- 用户管理
- 成就管理
- 基础数据管理（学段、教材版本）
- 系统监控

### 技术特点

- **前后端分离**：Vue.js + FastAPI
- **异步任务处理**：Celery + Redis
- **实时通信**：WebSocket
- **多AI服务商支持**：适配器模式集成魔搭、智谱、OpenAI等
- **容器化部署**：Docker + Docker Compose
- **安全性**：JWT认证、RBAC权限、数据加密

---

## 系统架构

### 整体架构图

```

┌─────────────────────────────────────────────────────────────────┐
│                         用户层 (User Layer)                      │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐          │
│  │  教师端Web   │  │  学生端Web   │  │  管理端Web   │          │
│  │   (Vue.js)   │  │   (Vue.js)   │  │   (Vue.js)   │          │
│  └──────────────┘  └──────────────┘  └──────────────┘          │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                      接入层 (Gateway Layer)                      │
│                    ┌──────────────────┐                         │
│                    │  Nginx (反向代理)  │                        │
│                    └──────────────────┘                         │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                     应用层 (Application Layer)                   │
│                        FastAPI 后端服务                          │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐          │
│  │ 用户模块  │ │ 班级模块  │ │ 诗词模块  │ │ AI模块   │          │
│  └──────────┘ └──────────┘ └──────────┘ └──────────┘          │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                     任务层 (Task Layer)                          │
│                      Celery Worker 集群                          │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                   AI服务层 (AI Service Layer)                    │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐                        │
│  │魔搭适配器 │ │智谱适配器 │ │OpenAI适配器│                        │
│  └──────────┘ └──────────┘ └──────────┘                        │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                    数据层 (Data Layer)                           │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐         │
│  │  PostgreSQL   │  │    Redis      │  │  文件存储     │         │
│  └──────────────┘  └──────────────┘  └──────────────┘         │
└─────────────────────────────────────────────────────────────────┘
```

### 架构说明

**用户层**
- 三个独立的Vue.js单页应用
- 使用Element Plus UI组件库
- Axios处理HTTP请求
- Pinia状态管理

**接入层**
- Nginx反向代理
- 静态资源服务
- SSL/TLS终止
- 负载均衡（可选）

**应用层**
- FastAPI提供RESTful API
- WebSocket实时通信
- JWT认证和RBAC授权
- 请求验证和错误处理

**任务层**
- Celery异步任务队列
- Redis作为消息代理
- 支持任务重试和失败处理
- 任务进度实时推送

**AI服务层**
- 适配器模式统一接口
- 支持多服务商切换
- 智能调度和失败回退
- 调用指标收集

**数据层**
- PostgreSQL主数据库
- Redis缓存和消息队列
- 本地文件存储（可扩展到OSS）

---

## 技术栈

### 后端技术栈

| 技术 | 版本 | 用途 |
|------|------|------|
| Python | 3.9+ | 编程语言 |
| FastAPI | 0.104+ | Web框架 |
| SQLAlchemy | 2.0+ | ORM |
| Alembic | 1.12+ | 数据库迁移 |
| Pydantic | 2.0+ | 数据验证 |
| Celery | 5.3+ | 异步任务 |
| Redis | 6.0+ | 缓存/消息队列 |
| PostgreSQL | 14+ | 数据库 |
| python-jose | 3.3+ | JWT |
| bcrypt | 4.0+ | 密码哈希 |
| slowapi | 0.1+ | 速率限制 |

### 前端技术栈

| 技术 | 版本 | 用途 |
|------|------|------|
| Vue.js | 3.3+ | 前端框架 |
| Vite | 4.4+ | 构建工具 |
| Element Plus | 2.4+ | UI组件库 |
| Vue Router | 4.2+ | 路由管理 |
| Pinia | 2.1+ | 状态管理 |
| Axios | 1.5+ | HTTP客户端 |
| ECharts | 5.4+ | 数据可视化 |

### 开发工具

| 工具 | 用途 |
|------|------|
| Docker | 容器化 |
| Docker Compose | 容器编排 |
| Git | 版本控制 |
| pytest | 单元测试 |
| Black | 代码格式化 |
| Flake8 | 代码检查 |
| ESLint | 前端代码检查 |
| Prettier | 前端代码格式化 |

---

## 开发环境搭建

### 前置要求

- Python 3.9+
- Node.js 16+
- PostgreSQL 14+
- Redis 6+
- Docker & Docker Compose（可选）

### 快速开始

**1. 克隆项目**
```bash
git clone <repository-url>
cd poetry-teaching-platform
```

**2. 后端环境**
```bash
cd backend

# 创建虚拟环境
python -m venv venv

# 激活虚拟环境
# Windows
venv\Scripts\activate
# Linux/Mac
source venv/bin/activate

# 安装依赖
pip install -r requirements.txt

# 配置环境变量
cp .env.example .env
# 编辑.env文件，配置数据库等信息

# 数据库迁移
alembic upgrade head

# 初始化基础数据
python init_basic_data.py

# 启动开发服务器
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

**3. 前端环境**
```bash
cd frontend

# 安装依赖
npm install

# 配置环境变量
cp .env.development .env.local
# 编辑.env.local文件

# 启动开发服务器
npm run dev
```

**4. 启动Celery Worker**
```bash
cd backend

# 启动Worker
celery -A tasks worker --loglevel=info

# 启动Flower监控（可选）
celery -A tasks flower
```

**5. 使用Docker（推荐）**
```bash
# 开发环境
docker-compose -f docker-compose.dev.yml up -d

# 生产环境
docker-compose up -d
```

### 开发工具配置

**VSCode推荐插件**
- Python
- Pylance
- Vue Language Features (Volar)
- ESLint
- Prettier
- Docker

**VSCode配置（.vscode/settings.json）**
```json
{
  "python.linting.enabled": true,
  "python.linting.flake8Enabled": true,
  "python.formatting.provider": "black",
  "editor.formatOnSave": true,
  "[python]": {
    "editor.defaultFormatter": "ms-python.black-formatter"
  },
  "[vue]": {
    "editor.defaultFormatter": "esbenp.prettier-vscode"
  }
}
```

---

## 项目结构

### 后端结构

```
backend/
├── alembic/                 # 数据库迁移
│   ├── versions/           # 迁移脚本
│   └── env.py
├── routers/                # API路由
│   ├── auth.py            # 认证路由
│   ├── classes.py         # 班级路由
│   ├── poetry.py          # 诗词路由
│   ├── ai_generation.py   # AI生成路由
│   └── ...
├── uploads/               # 文件上传目录
│   ├── avatars/          # 用户头像
│   └── syllabi/          # 教学大纲
├── logs/                 # 日志文件
├── main.py              # 应用入口
├── config.py            # 配置管理
├── database.py          # 数据库连接
├── models.py            # 数据模型
├── schemas.py           # Pydantic模式
├── auth.py              # 认证逻辑
├── tasks.py             # Celery任务
├── ai_adapters.py       # AI适配器
├── ai_scheduler.py      # AI调度器
├── encryption_service.py # 加密服务
├── websocket_manager.py  # WebSocket管理
├── redis_client.py       # Redis客户端
├── requirements.txt      # Python依赖
└── alembic.ini          # Alembic配置
```

### 前端结构

```
frontend/
├── public/              # 静态资源
├── src/
│   ├── assets/         # 资源文件
│   ├── components/     # 公共组件
│   ├── views/          # 页面组件
│   │   ├── teacher/   # 教师端页面
│   │   ├── student/   # 学生端页面
│   │   └── admin/     # 管理端页面
│   ├── router/        # 路由配置
│   ├── stores/        # Pinia状态
│   ├── api/           # API封装
│   ├── utils/         # 工具函数
│   ├── App.vue        # 根组件
│   └── main.js        # 入口文件
├── package.json       # 依赖配置
└── vite.config.js     # Vite配置
```

---

## 核心模块说明

### 1. 认证模块 (auth.py)

**功能**
- 用户注册和登录
- JWT令牌生成和验证
- 密码哈希和验证
- 当前用户获取

**核心函数**
```python
def get_password_hash(password: str) -> str
def verify_password(plain_password: str, hashed_password: str) -> bool
def create_access_token(data: dict) -> str
def get_current_user(token: str) -> User
```

**使用示例**
```python
from fastapi import Depends
from auth import get_current_user

@app.get("/api/v1/profile")
def get_profile(current_user: User = Depends(get_current_user)):
    return current_user
```

### 2. AI适配器模块 (ai_adapters.py)

**设计模式**
- 适配器模式
- 工厂模式

**核心类**
```python
class AIServiceAdapter(ABC):
    @abstractmethod
    def generate_text(self, prompt: str, **kwargs) -> str
    
    @abstractmethod
    def generate_image(self, prompt: str, **kwargs) -> str

class ModelScopeAdapter(AIServiceAdapter)
class ZhipuAdapter(AIServiceAdapter)
class OpenAIAdapter(AIServiceAdapter)

class AIServiceFactory:
    @classmethod
    def create_adapter(cls, provider: str, api_key: str) -> AIServiceAdapter
```

**使用示例**
```python
from ai_adapters import AIServiceFactory

adapter = AIServiceFactory.create_adapter("modelscope", api_key)
result = adapter.generate_text("生成诗歌鉴赏")
```

### 3. Celery任务模块 (tasks.py)

**任务类型**
- 大纲分析任务
- 教学材料生成任务
- 练习题生成任务
- 课程设计生成任务
- 鼓励语生成任务

**任务示例**
```python
@celery_app.task(bind=True)
def generate_teaching_material(self, user_id: str, poetry_id: str, material_type: str):
    try:
        # 更新进度
        self.update_state(state='PROGRESS', meta={'progress': 10})
        
        # 执行任务
        result = do_generation()
        
        # 推送完成通知
        publish_task_update(user_id, {'status': 'completed'})
        
        return result
    except Exception as e:
        publish_task_update(user_id, {'status': 'failed', 'error': str(e)})
        raise
```

### 4. WebSocket模块 (websocket_manager.py)

**功能**
- 连接管理
- 消息推送
- 心跳保持

**核心类**
```python
class ConnectionManager:
    async def connect(self, websocket: WebSocket, user_id: str)
    def disconnect(self, websocket: WebSocket, user_id: str)
    async def send_personal_message(self, message: dict, user_id: str)
```

**使用示例**
```python
@app.websocket("/ws/{user_id}")
async def websocket_endpoint(websocket: WebSocket, user_id: str):
    await manager.connect(websocket, user_id)
    try:
        while True:
            data = await websocket.receive_text()
            if data == "ping":
                await websocket.send_text("pong")
    except WebSocketDisconnect:
        manager.disconnect(websocket, user_id)
```

### 5. 课程设计管理模块

**前端组件**

**CourseDesignList.vue**
- 路径：`frontend/src/views/ai/CourseDesignList.vue`
- 功能：课程设计列表管理页面
- 特性：
  - 卡片/表格视图切换
  - 搜索和筛选（按主题、年级）
  - 分页导航
  - 快速操作（查看、编辑、删除）

**CourseDesignDetail.vue**
- 路径：`frontend/src/views/ai/CourseDesignDetail.vue`
- 功能：课程设计详情和编辑页面
- 模式：
  - 查看模式：Markdown渲染显示
  - 编辑模式：Markdown编辑器
- 特性：
  - 模式切换
  - 保存、取消、删除操作
  - 导出功能（Markdown、TXT、PDF）

**MarkdownEditor.vue（增强版）**
- 路径：`frontend/src/components/MarkdownEditor.vue`
- 增强功能：
  - 工具栏（标题、粗体、斜体、列表、链接等）
  - 分屏预览模式
  - 全屏编辑模式
  - 自动保存草稿（防抖3秒）
  - 语法高亮
  - 快捷键支持

**Props示例**
```javascript
<MarkdownEditor
  v-model="content"
  :height="'600px'"
  :toolbar="true"
  :preview="true"
  :autosave="true"
  @save="handleSave"
  @autosave="handleAutosave"
/>
```

**后端API**

**课程设计路由（routers/course_designs_router.py）**

核心端点：
- `GET /api/course-designs` - 获取课程设计列表（支持搜索、筛选、排序）
- `GET /api/course-designs/:id` - 获取单个课程设计详情
- `POST /api/course-designs` - AI生成课程设计（异步任务）
- `POST /api/course-designs/manual` - 手动创建课程设计
- `PUT /api/course-designs/:id` - 更新课程设计（完整更新）
- `DELETE /api/course-designs/:id` - 删除课程设计

**查询参数示例**
```python
@router.get("/course-designs")
def get_course_designs(
    page: int = 1,
    limit: int = 12,
    search: str = None,  # 按主题搜索
    grade: str = None,   # 按年级筛选
    sort: str = "created_at",  # 排序字段
    order: str = "desc",  # 排序方向
    current_user: User = Depends(get_current_user)
):
    # 实现代码
    pass
```

**数据模型**

CourseDesign模型已存在，包含以下字段：
- `id`: UUID主键
- `user_id`: 创建者ID
- `theme`: 课程主题
- `grade_level`: 适用年级
- `class_hours`: 课时数
- `objectives`: 教学目标
- `key_points`: 教学重点
- `custom_requirements`: 自定义要求
- `content`: 课程内容（Markdown格式）
- `created_at`: 创建时间
- `updated_at`: 更新时间

**数据库索引**
```sql
CREATE INDEX idx_course_designs_theme ON course_designs(theme);
CREATE INDEX idx_course_designs_grade ON course_designs(grade_level);
CREATE INDEX idx_course_designs_created ON course_designs(created_at);
CREATE INDEX idx_course_designs_user ON course_designs(user_id);
```

---

## 开发规范

### 代码风格

**Python代码规范**
- 遵循PEP 8规范
- 使用Black格式化代码
- 使用Flake8检查代码
- 函数和类添加文档字符串
- 类型注解（Type Hints）

**示例**
```python
def create_user(
    username: str,
    email: str,
    password: str,
    role: str = "student"
) -> User:
    """
    创建新用户
    
    Args:
        username: 用户名
        email: 邮箱
        password: 密码
        role: 角色（默认为student）
    
    Returns:
        User: 创建的用户对象
    
    Raises:
        ValueError: 用户名或邮箱已存在
    """
    # 实现代码
    pass
```

**JavaScript/Vue代码规范**
- 遵循ESLint规则
- 使用Prettier格式化
- 组件名使用PascalCase
- 变量名使用camelCase
- 常量使用UPPER_CASE

### 命名规范

**数据库表名**
- 使用复数形式
- 小写字母，下划线分隔
- 示例：`users`, `class_memberships`

**API端点**
- RESTful风格
- 使用复数名词
- 示例：`/api/v1/users`, `/api/v1/classes/{id}`

**变量命名**
- Python：snake_case
- JavaScript：camelCase
- 常量：UPPER_CASE
- 类名：PascalCase

### Git提交规范

**提交消息格式**
```
<type>(<scope>): <subject>

<body>

<footer>
```

**Type类型**
- `feat`: 新功能
- `fix`: 修复bug
- `docs`: 文档更新
- `style`: 代码格式调整
- `refactor`: 重构
- `test`: 测试相关
- `chore`: 构建/工具相关

**示例**
```
feat(auth): 添加JWT令牌刷新功能

实现了JWT令牌自动刷新机制，提高用户体验

Closes #123
```

### 错误处理规范

**自定义异常**
```python
class AIServiceException(Exception):
    """AI服务异常"""
    def __init__(self, message: str, provider: str = None):
        self.message = message
        self.provider = provider
        super().__init__(self.message)
```

**统一错误响应**
```json
{
  "error": {
    "code": "ERROR_CODE",
    "message": "错误描述",
    "details": {}
  }
}
```

---

## API设计规范

### RESTful API设计

**资源命名**
- 使用名词复数
- 避免动词
- 使用连字符分隔

**HTTP方法**
- GET: 获取资源
- POST: 创建资源
- PUT: 完整更新资源
- PATCH: 部分更新资源
- DELETE: 删除资源

**状态码使用**
- 200: 成功
- 201: 创建成功
- 204: 删除成功（无内容）
- 400: 请求参数错误
- 401: 未认证
- 403: 无权限
- 404: 资源不存在
- 500: 服务器错误

**API版本控制**
- 使用URL路径版本：`/api/v1/`
- 主版本号变更表示不兼容更新

### 请求/响应格式

**分页请求**
```
GET /api/v1/poetry?page=1&limit=20&search=李白
```

**分页响应**
```json
{
  "items": [...],
  "total": 100,
  "page": 1,
  "pages": 5,
  "limit": 20
}
```

**错误响应**
```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "请求参数验证失败",
    "details": {
      "field": "email",
      "message": "邮箱格式不正确"
    }
  }
}
```

### API文档

**使用FastAPI自动生成**
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`
- OpenAPI JSON: `http://localhost:8000/openapi.json`

**添加API文档**
```python
@app.post(
    "/api/v1/users",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    summary="创建用户",
    description="创建新用户账户",
    tags=["用户管理"]
)
def create_user(user: UserCreate):
    """
    创建新用户
    
    - **username**: 用户名（3-20字符）
    - **email**: 邮箱地址
    - **password**: 密码（至少8字符）
    - **role**: 角色（teacher/student）
    """
    pass
```

---

## 数据库设计

### 核心表结构

**users表**
```sql
CREATE TABLE users (
    id UUID PRIMARY KEY,
    username VARCHAR(50) UNIQUE NOT NULL,
    email VARCHAR(100) UNIQUE NOT NULL,
    hashed_password VARCHAR(255) NOT NULL,
    role VARCHAR(20) NOT NULL,
    avatar_url VARCHAR(255),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_users_username ON users(username);
CREATE INDEX idx_users_email ON users(email);
CREATE INDEX idx_users_role ON users(role);
```

**classes表**
```sql
CREATE TABLE classes (
    id UUID PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    description TEXT,
    invite_code VARCHAR(6) UNIQUE NOT NULL,
    teacher_id UUID REFERENCES users(id),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_classes_teacher ON classes(teacher_id);
CREATE INDEX idx_classes_invite_code ON classes(invite_code);
```

### 数据库迁移

**创建迁移**
```bash
alembic revision --autogenerate -m "描述"
```

**执行迁移**
```bash
alembic upgrade head
```

**回滚迁移**
```bash
alembic downgrade -1
```

### 查询优化

**使用索引**
- 为外键创建索引
- 为常用查询字段创建索引
- 避免过多索引影响写入性能

**避免N+1查询**
```python
# 不好的做法
users = session.query(User).all()
for user in users:
    print(user.classes)  # 每次都查询数据库

# 好的做法
users = session.query(User).options(
    joinedload(User.classes)
).all()
```

**使用连接池**
```python
engine = create_engine(
    DATABASE_URL,
    pool_size=20,
    max_overflow=0,
    pool_pre_ping=True
)
```

---

## 测试指南

### 单元测试

**测试文件命名**
- 文件名：`test_<module>.py`
- 测试类：`Test<ClassName>`
- 测试函数：`test_<function_name>`

**测试示例**
```python
import pytest
from auth import get_password_hash, verify_password

def test_password_hashing():
    """测试密码哈希"""
    password = "test123"
    hashed = get_password_hash(password)
    
    assert hashed != password
    assert verify_password(password, hashed)
    assert not verify_password("wrong", hashed)

@pytest.fixture
def test_user(db_session):
    """测试用户fixture"""
    user = User(
        username="testuser",
        email="test@example.com",
        hashed_password=get_password_hash("test123"),
        role="student"
    )
    db_session.add(user)
    db_session.commit()
    return user

def test_create_class(test_user, db_session):
    """测试创建班级"""
    class_obj = Class(
        name="测试班级",
        teacher_id=test_user.id,
        invite_code="ABC123"
    )
    db_session.add(class_obj)
    db_session.commit()
    
    assert class_obj.id is not None
    assert class_obj.name == "测试班级"
```

**运行测试**
```bash
# 运行所有测试
pytest

# 运行特定文件
pytest tests/test_auth.py

# 运行特定测试
pytest tests/test_auth.py::test_password_hashing

# 显示覆盖率
pytest --cov=. --cov-report=html
```

### 集成测试

**API测试**
```python
from fastapi.testclient import TestClient
from main import app

client = TestClient(app)

def test_register_user():
    """测试用户注册"""
    response = client.post(
        "/api/v1/auth/register",
        json={
            "username": "newuser",
            "email": "new@example.com",
            "password": "password123",
            "role": "student"
        }
    )
    assert response.status_code == 201
    data = response.json()
    assert data["username"] == "newuser"
    assert "id" in data

def test_login():
    """测试用户登录"""
    response = client.post(
        "/api/v1/auth/login",
        data={
            "username": "testuser",
            "password": "test123"
        }
    )
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
```

### 测试数据库

**使用测试数据库**
```python
# conftest.py
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from database import Base

TEST_DATABASE_URL = "postgresql://user:pass@localhost/test_db"

@pytest.fixture(scope="session")
def engine():
    engine = create_engine(TEST_DATABASE_URL)
    Base.metadata.create_all(engine)
    yield engine
    Base.metadata.drop_all(engine)

@pytest.fixture
def db_session(engine):
    Session = sessionmaker(bind=engine)
    session = Session()
    yield session
    session.rollback()
    session.close()
```

---

## 部署指南

详细部署指南请参考：
- [DEPLOYMENT.md](../DEPLOYMENT.md) - 完整部署文档
- [QUICKSTART_DEPLOYMENT.md](../QUICKSTART_DEPLOYMENT.md) - 快速部署指南

### 开发环境部署

```bash
docker-compose -f docker-compose.dev.yml up -d
```

### 生产环境部署

```bash
docker-compose up -d
```

### 环境变量配置

关键环境变量：
- `DATABASE_URL`: 数据库连接字符串
- `REDIS_URL`: Redis连接字符串
- `SECRET_KEY`: JWT密钥
- `CORS_ORIGINS`: 允许的跨域源

---

## 常见问题

### Q1: 数据库连接失败

**检查项**
- 数据库服务是否启动
- 连接字符串是否正确
- 数据库用户权限是否足够
- 防火墙是否阻止连接

### Q2: Celery任务不执行

**检查项**
- Celery Worker是否启动
- Redis是否正常运行
- 任务是否正确注册
- 查看Worker日志

### Q3: WebSocket连接失败

**检查项**
- Nginx配置是否支持WebSocket
- 防火墙是否开放端口
- 客户端连接URL是否正确

### Q4: AI服务调用失败

**检查项**
- API密钥是否有效
- API额度是否充足
- 网络连接是否正常
- 查看错误日志

---

## 贡献指南

### 提交代码流程

1. Fork项目
2. 创建功能分支：`git checkout -b feature/new-feature`
3. 提交代码：`git commit -m 'feat: 添加新功能'`
4. 推送分支：`git push origin feature/new-feature`
5. 创建Pull Request

### 代码审查标准

- 代码符合规范
- 通过所有测试
- 添加必要的文档
- 无明显性能问题
- 无安全漏洞

---

## 参考资源

### 官方文档

- [FastAPI文档](https://fastapi.tiangolo.com/)
- [Vue.js文档](https://vuejs.org/)
- [SQLAlchemy文档](https://docs.sqlalchemy.org/)
- [Celery文档](https://docs.celeryproject.org/)

### 相关项目

- [Element Plus](https://element-plus.org/)
- [Pinia](https://pinia.vuejs.org/)
- [Alembic](https://alembic.sqlalchemy.org/)

---

**最后更新：2024-01-15**


---

## 公共诗词库功能

### 功能概述

公共诗词库允许管理员添加公共诗词资源，供所有用户查看和使用。详细文档请参考 [公共诗词库使用指南](PUBLIC_POETRY_GUIDE.md)。

### 数据库变更

在 `poetry` 表中新增字段：
- `semester`: 学期（上册/下册）
- `unit`: 单元/课文位置
- `is_public`: 是否为公共诗词

### 应用迁移

```bash
cd backend
alembic upgrade head
```

### 批量导入诗词

导入部编人教版1-6年级古诗词（约75首）：

```bash
# Windows
import_poetry.bat

# 或手动运行
cd backend
python scripts/import_primary_poetry.py admin
```

### API 变更

**诗词查询 API** (`GET /api/poetry`)

新增查询参数：
- `semester`: 按学期筛选
- `public_only`: 仅查看公共诗词
- `my_poetry_only`: 默认改为 `false`（显示自己的+公共的）

**权限控制**：
- 管理员可以创建和修改公共诗词
- 普通用户只能创建私有诗词
- 所有用户都可以查看公共诗词

### 开发注意事项

1. **权限检查**：创建/更新诗词时检查 `is_public` 权限
2. **数据隔离**：查询时使用 `OR` 条件（自己的 OR 公共的）
3. **级联删除**：删除公共诗词需谨慎，会影响所有用户
4. **索引优化**：`is_public` 字段已添加索引

### 测试建议

```python
def test_public_poetry_visibility():
    """测试公共诗词对所有用户可见"""
    # 管理员创建公共诗词
    admin_token = login_as_admin()
    poetry = create_poetry(admin_token, is_public=True)
    
    # 普通用户可以查看
    user_token = login_as_user()
    response = get_poetry(user_token, poetry.id)
    assert response.status_code == 200
    
def test_non_admin_cannot_create_public():
    """测试非管理员不能创建公共诗词"""
    user_token = login_as_user()
    response = create_poetry(user_token, is_public=True)
    # 应该成功创建，但 is_public 被强制设为 False
    assert response.json()["is_public"] == False
```
