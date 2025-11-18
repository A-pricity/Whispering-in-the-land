# 诗词里的山河古诗文AI教辅备课平台

一个面向古诗文教师的AI辅助备课与教学平台，支持教学大纲分析、AI内容生成、在线测验和学情监控。

## 技术栈

- **后端**: FastAPI (Python 3.11+)
- **数据库**: PostgreSQL 14+
- **缓存/消息队列**: Redis 6+
- **异步任务**: Celery
- **容器化**: Docker + Docker Compose

## 项目结构

```
.
├── backend/                 # 后端代码
│   ├── alembic/            # 数据库迁移
│   ├── models.py           # 数据模型
│   ├── config.py           # 配置管理
│   ├── database.py         # 数据库连接
│   ├── redis_client.py     # Redis客户端
│   ├── main.py             # FastAPI应用
│   ├── requirements.txt    # Python依赖
│   └── Dockerfile          # 后端Docker镜像
├── docker-compose.yml      # Docker Compose配置
├── .env.example            # 环境变量示例
└── README.md               # 项目文档
```

## 快速开始

### 前置要求

- Docker 20.10+
- Docker Compose 2.0+

### 安装步骤

1. **克隆项目**
```bash
git clone <repository-url>
cd poetry-teaching-platform
```

2. **配置环境变量**
```bash
cp .env.example .env
# 编辑.env文件，设置安全的密码和密钥
```

3. **启动服务**
```bash
docker-compose up -d
```

4. **初始化数据库**
```bash
# 进入后端容器
docker-compose exec backend bash

# 运行数据库迁移
alembic upgrade head
```

5. **访问应用**
- API文档: http://localhost:8000/docs
- 健康检查: http://localhost:8000/health

### 本地开发

如果不使用Docker，可以本地运行：

1. **安装依赖**
```bash
cd backend
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

2. **配置环境变量**
```bash
cp .env.example .env
# 编辑.env文件
```

3. **启动PostgreSQL和Redis**
```bash
# 使用Docker启动数据库服务
docker-compose up -d postgres redis
```

4. **运行数据库迁移**
```bash
cd backend
alembic upgrade head
```

5. **启动应用**
```bash
# 启动FastAPI
python main.py

# 启动Celery Worker（新终端）
celery -A tasks.celery_app worker --loglevel=info

# 启动Celery Beat（新终端）
celery -A tasks.celery_app beat --loglevel=info
```

## 数据库迁移

### 创建新迁移
```bash
cd backend
alembic revision --autogenerate -m "描述迁移内容"
```

### 应用迁移
```bash
alembic upgrade head
```

### 回滚迁移
```bash
alembic downgrade -1
```

## 📚 文档

### 完整文档中心

访问 [文档中心](docs/README.md) 查看所有文档。

### 快速链接

**用户文档**
- [教师端使用手册](docs/USER_MANUAL_TEACHER.md) - 教师完整使用指南
- [学生端使用手册](docs/USER_MANUAL_STUDENT.md) - 学生完整使用指南
- [课程设计管理指南](docs/COURSE_DESIGN_MANAGEMENT_GUIDE.md) - 课程设计管理功能详解
- [课程设计快速参考](docs/COURSE_DESIGN_QUICK_REFERENCE.md) - 功能速查表
- [AI服务配置指南](docs/AI_SERVICE_CONFIGURATION_GUIDE.md) - AI服务商配置详解

**开发文档**
- [开发者指南](docs/DEVELOPER_GUIDE.md) - 系统架构与开发规范
- [API文档](docs/API_DOCUMENTATION.md) - RESTful API接口文档
- 交互式API文档: http://localhost:8000/docs (Swagger UI)
- ReDoc文档: http://localhost:8000/redoc

**部署文档**
- [部署指南](DEPLOYMENT.md) - 完整部署文档
- [快速部署指南](QUICKSTART_DEPLOYMENT.md) - 5分钟快速部署
- [开发环境搭建](DEVELOPMENT.md) - 本地开发环境配置

## 核心功能

- ✅ 用户认证与授权（JWT）
- ✅ 班级管理（教师/学生）
- ✅ 多AI服务商密钥管理
- ✅ 教学大纲上传与分析
- ✅ 诗词库管理
- ✅ AI教学材料生成
- ✅ AI练习题生成
- ✅ 在线测验与智能批改
- ✅ 错题本与学情分析
- ✅ 成就系统
- ✅ WebSocket实时通信

## 开发指南

### 代码规范

- 遵循PEP 8 Python代码规范
- 使用类型注解
- 编写文档字符串
- 保持函数简洁（单一职责）

### 测试

```bash
cd backend
pytest
```

### 日志

日志文件位于 `backend/logs/app.log`

## 部署

### 生产环境配置

1. 修改 `.env` 文件中的密钥和密码
2. 设置 `DEBUG=False`
3. 配置HTTPS证书
4. 使用生产级数据库配置

### 监控

- 健康检查: `/health`
- Prometheus指标: `/metrics`（待实现）

## 许可证

[待定]

## 贡献

欢迎提交Issue和Pull Request！

## 联系方式

[2827867731@qq.com]
