# 快速开始指南

本指南帮助您快速启动和运行诗词里的山河古诗文AI教辅备课平台。

## 方式一：使用自动化脚本（推荐）

### Linux/Mac

```bash
# 赋予执行权限
chmod +x setup.sh

# 运行初始化脚本
./setup.sh
```

### Windows

```cmd
# 双击运行或在命令行执行
setup.bat
```

脚本会自动完成以下操作：
- 创建并配置.env文件（生成随机密钥）
- 创建必要的目录
- 启动PostgreSQL和Redis
- 构建并启动后端服务
- 运行数据库迁移
- 启动Celery服务

## 方式二：手动步骤

### 1. 配置环境变量

```bash
# 复制环境变量模板
cp .env.example .env

# 编辑.env文件，设置以下关键配置：
# - DB_PASSWORD: 数据库密码
# - JWT_SECRET: JWT密钥（使用强随机字符串）
# - ENCRYPTION_KEY: 加密密钥
```

生成安全密钥的方法：

```bash
# 生成JWT密钥
openssl rand -hex 32

# 生成Fernet加密密钥（需要Python）
python3 -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

### 2. 启动数据库服务

```bash
docker-compose up -d postgres redis
```

### 3. 等待数据库就绪

```bash
# 检查PostgreSQL
docker-compose exec postgres pg_isready -U postgres

# 检查Redis
docker-compose exec redis redis-cli ping
```

### 4. 构建并启动后端

```bash
docker-compose up -d --build backend
```

### 5. 运行数据库迁移

```bash
docker-compose exec backend alembic upgrade head
```

### 6. 启动Celery服务

```bash
docker-compose up -d celery_worker celery_beat
```

## 验证安装

### 1. 检查服务状态

```bash
docker-compose ps
```

所有服务应该显示为"Up"状态。

### 2. 访问API文档

打开浏览器访问：http://localhost:8000/docs

您应该能看到FastAPI自动生成的交互式API文档。

### 3. 健康检查

```bash
curl http://localhost:8000/health
```

应该返回：
```json
{
  "status": "healthy",
  "app_name": "诗词里的山河古诗文AI教辅备课平台",
  "version": "1.0.0"
}
```

### 4. 测试Celery

```bash
# 进入后端容器
docker-compose exec backend python

# 在Python shell中执行
>>> from tasks import test_task
>>> result = test_task.delay()
>>> result.get()
```

应该返回：`{'status': 'success', 'message': 'Celery is working!'}`

## 常见问题

### 端口冲突

如果端口已被占用，可以修改`docker-compose.yml`中的端口映射：

```yaml
services:
  backend:
    ports:
      - "8001:8000"  # 将8000改为其他端口
```

### 数据库连接失败

1. 确保PostgreSQL容器正在运行：
```bash
docker-compose ps postgres
```

2. 检查数据库日志：
```bash
docker-compose logs postgres
```

3. 验证.env中的DATABASE_URL配置正确

### Redis连接失败

1. 确保Redis容器正在运行：
```bash
docker-compose ps redis
```

2. 检查Redis日志：
```bash
docker-compose logs redis
```

### 查看应用日志

```bash
# 查看后端日志
docker-compose logs -f backend

# 查看Celery Worker日志
docker-compose logs -f celery_worker

# 查看所有服务日志
docker-compose logs -f
```

## 停止服务

```bash
# 停止所有服务
docker-compose down

# 停止并删除数据卷（警告：会删除所有数据）
docker-compose down -v
```

## 重启服务

```bash
# 重启所有服务
docker-compose restart

# 重启特定服务
docker-compose restart backend
```

## 下一步

安装完成后，您可以：

1. 查看[API文档](http://localhost:8000/docs)了解可用的API端点
2. 阅读[README.md](README.md)了解项目架构和功能
3. 开始实现后续任务（用户认证、班级管理等）

## 开发模式

如果需要在本地开发而不使用Docker：

1. 安装Python 3.11+
2. 创建虚拟环境：
```bash
cd backend
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
```

3. 安装依赖：
```bash
pip install -r requirements.txt
```

4. 启动数据库（使用Docker）：
```bash
docker-compose up -d postgres redis
```

5. 运行迁移：
```bash
alembic upgrade head
```

6. 启动应用：
```bash
# 终端1：FastAPI
python main.py

# 终端2：Celery Worker
celery -A tasks.celery_app worker --loglevel=info

# 终端3：Celery Beat
celery -A tasks.celery_app beat --loglevel=info
```

## 获取帮助

如果遇到问题：

1. 检查日志文件：`backend/logs/app.log`
2. 查看Docker日志：`docker-compose logs`
3. 提交Issue到项目仓库

祝您使用愉快！
