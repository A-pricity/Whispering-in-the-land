# Windows 本地手动安装指南（不使用 Docker）

⚠️ **警告**：此方法较复杂，推荐使用 Docker Desktop。

## 前置要求

### 1. 安装 Python 3.11+
- 下载：https://www.python.org/downloads/
- 安装时勾选 "Add Python to PATH"

### 2. 安装 PostgreSQL 14+
- 下载：https://www.postgresql.org/download/windows/
- 安装时记住设置的密码
- 默认端口：5432

### 3. 安装 Redis
- 下载：https://github.com/microsoftarchive/redis/releases
- 或使用 Memurai（Redis for Windows）：https://www.memurai.com/
- 默认端口：6379

## 安装步骤

### 1. 创建 Python 虚拟环境
```cmd
cd backend
python -m venv venv
venv\Scripts\activate
```

### 2. 安装 Python 依赖
```cmd
pip install -r requirements.txt
```

### 3. 创建数据库
```cmd
# 使用 psql 命令行工具
psql -U postgres
```

在 psql 中执行：
```sql
CREATE DATABASE poetry_platform;
CREATE USER poetry_user WITH PASSWORD 'your_password';
GRANT ALL PRIVILEGES ON DATABASE poetry_platform TO poetry_user;
\q
```

### 4. 配置环境变量
复制 `.env.example` 为 `.env`，修改以下配置：

```env
# 数据库配置
DATABASE_URL=postgresql://poetry_user:your_password@localhost:5432/poetry_platform

# Redis配置
REDIS_URL=redis://localhost:6379/0

# JWT密钥（生成随机字符串）
JWT_SECRET=your-secret-key-here

# 加密密钥（需要使用 Python 生成）
ENCRYPTION_KEY=your-encryption-key-here

# 其他配置
DEBUG=True
CORS_ORIGINS=["http://localhost:3000","http://localhost:8000"]
```

### 5. 生成加密密钥
```cmd
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```
将输出的密钥复制到 `.env` 文件的 `ENCRYPTION_KEY`。

### 6. 运行数据库迁移
```cmd
cd backend
alembic upgrade head
```

### 7. 启动服务

**终端 1 - FastAPI 后端：**
```cmd
cd backend
venv\Scripts\activate
python main.py
```

**终端 2 - Celery Worker：**
```cmd
cd backend
venv\Scripts\activate
celery -A tasks.celery_app worker --loglevel=info --pool=solo
```

**终端 3 - Celery Beat：**
```cmd
cd backend
venv\Scripts\activate
celery -A tasks.celery_app beat --loglevel=info --pool=solo
```

注意：Windows 上 Celery 需要使用 `--pool=solo` 参数。

## 验证安装

1. 访问 API 文档：http://localhost:8000/docs
2. 健康检查：http://localhost:8000/health

## 常见问题

### PostgreSQL 连接失败
- 检查 PostgreSQL 服务是否启动
- 验证用户名、密码和数据库名
- 确认端口 5432 未被占用

### Redis 连接失败
- 检查 Redis 服务是否启动
- 确认端口 6379 未被占用

### Celery 启动失败
- Windows 上必须使用 `--pool=solo` 参数
- 确保 Redis 正在运行

## 推荐方案

**强烈建议使用 Docker Desktop**，它会自动处理所有依赖和配置，避免手动安装的复杂性。

Docker Desktop 下载：https://www.docker.com/products/docker-desktop/
