# 部署文档 - 诗词里的山河古诗文AI教辅备课平台

## 目录

- [系统要求](#系统要求)
- [快速开始](#快速开始)
- [生产环境部署](#生产环境部署)
- [开发环境部署](#开发环境部署)
- [配置说明](#配置说明)
- [数据备份与恢复](#数据备份与恢复)
- [监控与维护](#监控与维护)
- [故障排查](#故障排查)

## 系统要求

### 硬件要求

**最低配置:**
- CPU: 2核
- 内存: 4GB
- 磁盘: 20GB

**推荐配置:**
- CPU: 4核或以上
- 内存: 8GB或以上
- 磁盘: 50GB或以上（SSD推荐）

### 软件要求

- Docker 20.10+
- Docker Compose 2.0+
- Git（可选，用于代码管理）

### 操作系统支持

- Linux (Ubuntu 20.04+, CentOS 7+, Debian 10+)
- macOS 10.15+
- Windows 10/11 (需要Docker Desktop)

## 快速开始

### 1. 克隆代码

```bash
git clone <repository-url>
cd poetry-teaching-platform
```

### 2. 配置环境变量

```bash
# 复制环境变量模板
cp .env.example .env

# 编辑.env文件，填写必要的配置
nano .env  # 或使用其他编辑器
```

**必须修改的配置项:**
- `DB_PASSWORD`: 数据库密码
- `JWT_SECRET`: JWT密钥（至少32字符）
- `ENCRYPTION_KEY`: 加密密钥
- `CORS_ORIGINS`: 允许的前端域名

### 3. 生成密钥

```bash
# 生成JWT密钥
python -c "import secrets; print(secrets.token_urlsafe(32))"

# 生成加密密钥
python backend/generate_encryption_key.py
```

### 4. 执行部署

**Linux/Mac:**
```bash
chmod +x deploy.sh
./deploy.sh
```

**Windows:**
```cmd
deploy.bat
```

### 5. 访问应用

部署完成后，可以通过以下地址访问：

- 前端应用: http://localhost:80
- 后端API: http://localhost:8000
- API文档: http://localhost:8000/docs
- Flower监控: http://localhost:5555

## 生产环境部署

### 1. 服务器准备

#### 安装Docker

**Ubuntu/Debian:**
```bash
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh
sudo usermod -aG docker $USER
```

**CentOS:**
```bash
sudo yum install -y yum-utils
sudo yum-config-manager --add-repo https://download.docker.com/linux/centos/docker-ce.repo
sudo yum install docker-ce docker-ce-cli containerd.io
sudo systemctl start docker
sudo systemctl enable docker
```

#### 安装Docker Compose

```bash
sudo curl -L "https://github.com/docker/compose/releases/latest/download/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
sudo chmod +x /usr/local/bin/docker-compose
```

### 2. 配置防火墙

```bash
# 开放必要的端口
sudo ufw allow 80/tcp    # HTTP
sudo ufw allow 443/tcp   # HTTPS
sudo ufw allow 22/tcp    # SSH
sudo ufw enable
```

### 3. 配置HTTPS（推荐）

使用Nginx反向代理和Let's Encrypt证书：

```bash
# 安装Certbot
sudo apt-get install certbot python3-certbot-nginx

# 获取SSL证书
sudo certbot --nginx -d yourdomain.com -d www.yourdomain.com
```

### 4. 生产环境配置

编辑`.env`文件，确保以下配置正确：

```bash
# 生产环境必须设置
DEBUG=False
LOG_LEVEL=INFO

# 使用强密码
DB_PASSWORD=<strong-password>
JWT_SECRET=<strong-secret-key>
ENCRYPTION_KEY=<encryption-key>

# 配置实际域名
CORS_ORIGINS=["https://yourdomain.com","https://www.yourdomain.com"]

# 配置资源限制
BACKEND_WORKERS=4
CELERY_CONCURRENCY=4
```

### 5. 执行部署

```bash
./deploy.sh
```

### 6. 设置自动备份

添加定时任务：

```bash
# 编辑crontab
crontab -e

# 添加每天凌晨2点执行备份
0 2 * * * /path/to/poetry-teaching-platform/backup.sh >> /var/log/poetry-backup.log 2>&1
```

## 开发环境部署

### 使用开发配置

```bash
# 使用开发环境配置文件
docker-compose -f docker-compose.dev.yml up -d

# 查看日志
docker-compose -f docker-compose.dev.yml logs -f
```

### 开发环境特性

- 代码热重载
- 详细的调试日志
- 开放的CORS策略
- 简化的密码配置

## 配置说明

### 环境变量详解

#### 数据库配置

```bash
POSTGRES_DB=poetry_platform          # 数据库名称
POSTGRES_USER=postgres               # 数据库用户
POSTGRES_PORT=5432                   # 数据库端口
DB_PASSWORD=<password>               # 数据库密码
DB_POOL_SIZE=20                      # 连接池大小
DB_MAX_OVERFLOW=40                   # 最大溢出连接数
```

#### Redis配置

```bash
REDIS_PORT=6379                      # Redis端口
REDIS_PASSWORD=<password>            # Redis密码（可选）
```

#### 安全配置

```bash
JWT_SECRET=<secret>                  # JWT密钥（至少32字符）
JWT_ALGORITHM=HS256                  # JWT算法
JWT_EXPIRE_MINUTES=1440              # JWT过期时间（分钟）
ENCRYPTION_KEY=<key>                 # 数据加密密钥
```

#### 应用配置

```bash
DEBUG=False                          # 调试模式
LOG_LEVEL=INFO                       # 日志级别
BACKEND_PORT=8000                    # 后端端口
BACKEND_WORKERS=4                    # 后端工作进程数
FRONTEND_PORT=80                     # 前端端口
```

#### AI服务配置

```bash
AI_TIMEOUT=120                       # AI服务超时时间（秒）
AI_MAX_RETRIES=3                     # AI服务最大重试次数
```

#### Celery配置

```bash
CELERY_CONCURRENCY=4                 # Celery并发数
```

### Docker Compose服务说明

| 服务名 | 说明 | 端口 |
|--------|------|------|
| postgres | PostgreSQL数据库 | 5432 |
| redis | Redis缓存和消息队列 | 6379 |
| backend | FastAPI后端服务 | 8000 |
| celery_worker | Celery异步任务处理 | - |
| celery_beat | Celery定时任务调度 | - |
| celery_flower | Celery任务监控 | 5555 |
| frontend | Vue.js前端应用 | 80 |

## 数据备份与恢复

### 自动备份

使用提供的备份脚本：

```bash
# 执行备份
./backup.sh

# 备份文件位置
# - 数据库: backups/postgres/backup_YYYYMMDD_HHMMSS.sql.gz
# - 上传文件: backups/uploads/uploads_YYYYMMDD_HHMMSS.tar.gz
```

### 手动备份

#### 备份数据库

```bash
docker exec poetry_postgres pg_dump -U postgres poetry_platform > backup.sql
gzip backup.sql
```

#### 备份上传文件

```bash
tar -czf uploads_backup.tar.gz backend/uploads/
```

### 数据恢复

#### 列出可用备份

```bash
./restore.sh --list
```

#### 恢复数据库

```bash
./restore.sh --postgres backups/postgres/backup_20240101_120000.sql.gz
```

#### 恢复上传文件

```bash
./restore.sh --uploads backups/uploads/uploads_20240101_120000.tar.gz
```

## 监控与维护

### 查看服务状态

```bash
# 查看所有服务状态
docker-compose ps

# 查看服务资源使用
docker stats
```

### 查看日志

```bash
# 查看所有服务日志
docker-compose logs -f

# 查看特定服务日志
docker-compose logs -f backend
docker-compose logs -f celery_worker

# 查看最近100行日志
docker-compose logs --tail=100 backend
```

### 重启服务

```bash
# 重启所有服务
docker-compose restart

# 重启特定服务
docker-compose restart backend
docker-compose restart celery_worker
```

### 更新应用

```bash
# 拉取最新代码
git pull origin main

# 重新部署
./deploy.sh
```

### 清理资源

```bash
# 清理未使用的Docker资源
docker system prune -f

# 清理未使用的镜像
docker image prune -a -f

# 清理未使用的卷
docker volume prune -f
```

### Flower监控面板

访问 http://localhost:5555 查看Celery任务执行情况：

- 实时任务状态
- 任务执行历史
- Worker状态
- 任务统计

默认用户名和密码在`.env`文件中配置：
```bash
FLOWER_USER=admin
FLOWER_PASSWORD=<password>
```

## 故障排查

### 服务无法启动

**检查Docker服务:**
```bash
sudo systemctl status docker
sudo systemctl start docker
```

**检查端口占用:**
```bash
# Linux
sudo netstat -tulpn | grep :8000

# Mac
lsof -i :8000

# Windows
netstat -ano | findstr :8000
```

**查看详细错误:**
```bash
docker-compose logs backend
```

### 数据库连接失败

**检查数据库容器状态:**
```bash
docker-compose ps postgres
docker-compose logs postgres
```

**检查数据库连接:**
```bash
docker exec -it poetry_postgres psql -U postgres -d poetry_platform
```

**重置数据库:**
```bash
docker-compose down -v
docker-compose up -d postgres
docker-compose exec backend alembic upgrade head
```

### Celery任务不执行

**检查Celery Worker状态:**
```bash
docker-compose logs celery_worker
```

**检查Redis连接:**
```bash
docker exec -it poetry_redis redis-cli ping
```

**重启Celery服务:**
```bash
docker-compose restart celery_worker celery_beat
```

### 前端无法访问后端API

**检查CORS配置:**
确保`.env`文件中的`CORS_ORIGINS`包含前端域名。

**检查Nginx配置:**
```bash
docker exec poetry_frontend nginx -t
docker-compose logs frontend
```

### 磁盘空间不足

**清理Docker资源:**
```bash
docker system prune -a -f
docker volume prune -f
```

**清理旧日志:**
```bash
find backend/logs -name "*.log" -mtime +7 -delete
```

**清理旧备份:**
```bash
find backups -name "*.gz" -mtime +30 -delete
```

### 性能问题

**增加资源限制:**
编辑`docker-compose.yml`，调整资源限制：

```yaml
deploy:
  resources:
    limits:
      cpus: '4'
      memory: 4G
```

**优化数据库:**
```bash
docker exec poetry_postgres psql -U postgres -d poetry_platform -c "VACUUM ANALYZE;"
```

**增加Worker数量:**
编辑`.env`文件：
```bash
BACKEND_WORKERS=8
CELERY_CONCURRENCY=8
```

## 安全建议

1. **使用强密码**: 所有密码至少16字符，包含大小写字母、数字和特殊字符
2. **定期更新**: 定期更新Docker镜像和系统包
3. **限制访问**: 使用防火墙限制不必要的端口访问
4. **启用HTTPS**: 生产环境必须使用HTTPS
5. **定期备份**: 设置自动备份并定期测试恢复
6. **监控日志**: 定期检查日志文件，发现异常及时处理
7. **最小权限**: 使用非root用户运行应用
8. **网络隔离**: 使用Docker网络隔离不同服务

## 技术支持

如遇到问题，请：

1. 查看本文档的故障排查部分
2. 查看应用日志: `docker-compose logs`
3. 查看GitHub Issues
4. 联系技术支持团队

## 更新日志

### v1.0.0 (2024-01-01)
- 初始版本发布
- 支持Docker Compose部署
- 提供自动化部署脚本
- 支持数据备份和恢复
