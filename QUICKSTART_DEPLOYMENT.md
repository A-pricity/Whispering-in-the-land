# 快速部署指南

## 5分钟快速部署

### 前置条件

确保已安装：
- Docker 20.10+
- Docker Compose 2.0+

### 步骤1: 获取代码

```bash
git clone <repository-url>
cd poetry-teaching-platform
```

### 步骤2: 配置环境变量

```bash
# 复制环境变量模板
cp .env.example .env

# 生成JWT密钥
python -c "import secrets; print('JWT_SECRET=' + secrets.token_urlsafe(32))" >> .env

# 生成加密密钥
python backend/generate_encryption_key.py
```

编辑`.env`文件，至少修改以下配置：

```bash
DB_PASSWORD=your_secure_password_here
JWT_SECRET=<生成的JWT密钥>
ENCRYPTION_KEY=<生成的加密密钥>
CORS_ORIGINS=["http://localhost:80"]
```

### 步骤3: 一键部署

**Linux/Mac:**
```bash
chmod +x deploy.sh backup.sh restore.sh monitor.sh
./deploy.sh
```

**Windows:**
```cmd
deploy.bat
```

**使用Makefile (推荐):**
```bash
make deploy
```

### 步骤4: 访问应用

部署完成后访问：

- 🌐 前端应用: http://localhost:80
- 🔧 后端API: http://localhost:8000
- 📚 API文档: http://localhost:8000/docs
- 📊 任务监控: http://localhost:5555

## 常用命令

### 使用Makefile

```bash
make help          # 查看所有可用命令
make up            # 启动服务
make down          # 停止服务
make logs          # 查看日志
make backup        # 备份数据
make ps            # 查看状态
```

### 使用Docker Compose

```bash
# 启动服务
docker-compose up -d

# 停止服务
docker-compose down

# 查看日志
docker-compose logs -f

# 查看状态
docker-compose ps
```

## 开发环境

```bash
# 启动开发环境
make dev

# 或
docker-compose -f docker-compose.dev.yml up -d
```

开发环境特性：
- ✅ 代码热重载
- ✅ 详细调试日志
- ✅ 开放CORS策略

## 监控与维护

### 查看服务状态

```bash
./monitor.sh
```

### 备份数据

```bash
./backup.sh
```

### 恢复数据

```bash
# 列出备份
./restore.sh --list

# 恢复数据库
./restore.sh --postgres backups/postgres/backup_YYYYMMDD_HHMMSS.sql.gz
```

## 故障排查

### 服务无法启动

```bash
# 查看日志
docker-compose logs backend

# 重启服务
docker-compose restart
```

### 端口被占用

修改`.env`文件中的端口配置：

```bash
BACKEND_PORT=8001
FRONTEND_PORT=8080
```

### 数据库连接失败

```bash
# 检查数据库状态
docker-compose logs postgres

# 重启数据库
docker-compose restart postgres
```

## 生产环境部署

详细的生产环境部署指南请参考 [DEPLOYMENT.md](DEPLOYMENT.md)

关键步骤：
1. ✅ 使用强密码
2. ✅ 配置HTTPS
3. ✅ 设置防火墙
4. ✅ 配置自动备份
5. ✅ 启用监控

## 更新应用

```bash
# 拉取最新代码
git pull origin main

# 重新部署
make update

# 或
./deploy.sh
```

## 获取帮助

- 📖 完整文档: [DEPLOYMENT.md](DEPLOYMENT.md)
- 🐛 问题反馈: GitHub Issues
- 💬 技术支持: 联系开发团队

## 下一步

1. 创建管理员账户
2. 配置AI服务密钥
3. 上传教学大纲
4. 创建班级
5. 开始使用！

祝您使用愉快！🎉
