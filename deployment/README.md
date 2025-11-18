# 部署文件说明

本目录包含所有部署相关的配置文件和脚本。

## 文件结构

```
.
├── backend/
│   ├── Dockerfile              # 后端多阶段构建Dockerfile
│   └── .dockerignore          # 后端Docker构建忽略文件
├── frontend/
│   ├── Dockerfile              # 前端多阶段构建Dockerfile
│   ├── nginx.conf             # Nginx主配置
│   ├── default.conf           # Nginx虚拟主机配置（HTTP）
│   ├── nginx-ssl.conf.example # Nginx SSL配置示例（HTTPS）
│   └── .dockerignore          # 前端Docker构建忽略文件
├── docker-compose.yml          # 生产环境Docker Compose配置
├── docker-compose.dev.yml      # 开发环境Docker Compose配置
├── .env.example               # 环境变量模板
├── deploy.sh                  # Linux/Mac部署脚本
├── deploy.bat                 # Windows部署脚本
├── backup.sh                  # 数据备份脚本
├── restore.sh                 # 数据恢复脚本
├── monitor.sh                 # 服务监控脚本
├── Makefile                   # 便捷命令集合
├── DEPLOYMENT.md              # 详细部署文档
└── QUICKSTART_DEPLOYMENT.md   # 快速部署指南
```

## 核心文件说明

### Dockerfile文件

#### backend/Dockerfile
- **多阶段构建**: 分离构建和运行环境，减小镜像体积
- **非root用户**: 使用appuser运行应用，提高安全性
- **健康检查**: 内置健康检查机制
- **优化**: 使用虚拟环境和层缓存优化

#### frontend/Dockerfile
- **多阶段构建**: Node构建 + Nginx运行
- **静态资源**: 构建产物部署到Nginx
- **健康检查**: HTTP健康检查端点
- **轻量级**: 基于Alpine Linux

### Docker Compose文件

#### docker-compose.yml (生产环境)
- **完整服务栈**: 包含所有生产服务
- **资源限制**: CPU和内存限制
- **健康检查**: 服务依赖和健康检查
- **日志管理**: 日志轮转配置
- **网络隔离**: 独立网络配置

#### docker-compose.dev.yml (开发环境)
- **开发优化**: 代码热重载
- **调试模式**: 详细日志输出
- **简化配置**: 简单的密码和配置

### 部署脚本

#### deploy.sh / deploy.bat
自动化部署脚本，执行以下步骤：
1. 检查系统依赖
2. 验证环境变量
3. 备份现有数据
4. 停止旧服务
5. 构建新镜像
6. 启动新服务
7. 运行数据库迁移
8. 初始化基础数据
9. 健康检查
10. 显示服务状态

#### backup.sh
数据备份脚本：
- 备份PostgreSQL数据库
- 备份上传文件
- 压缩备份文件
- 清理旧备份

#### restore.sh
数据恢复脚本：
- 列出可用备份
- 恢复数据库
- 恢复上传文件
- 安全确认机制

#### monitor.sh
服务监控脚本：
- 检查容器状态
- 检查服务健康
- 检查数据库和Redis
- 检查系统资源
- 显示资源使用

### Nginx配置

#### nginx.conf
Nginx主配置文件：
- Worker进程配置
- 日志格式
- Gzip压缩
- 性能优化

#### default.conf
HTTP虚拟主机配置：
- API反向代理
- WebSocket支持
- 静态资源服务
- Vue Router支持

#### nginx-ssl.conf.example
HTTPS配置示例：
- SSL/TLS配置
- HTTP到HTTPS重定向
- 安全头部
- Let's Encrypt支持

### 环境变量

#### .env.example
环境变量模板，包含：
- 数据库配置
- Redis配置
- 安全配置（JWT、加密）
- CORS配置
- 应用配置
- AI服务配置
- Celery配置
- 监控配置

## 使用指南

### 快速开始

1. **复制环境变量**
   ```bash
   cp .env.example .env
   ```

2. **编辑配置**
   ```bash
   nano .env
   ```

3. **执行部署**
   ```bash
   ./deploy.sh
   ```

### 使用Makefile

```bash
# 查看所有命令
make help

# 启动服务
make up

# 查看日志
make logs

# 备份数据
make backup

# 查看状态
make ps
```

### 开发环境

```bash
# 启动开发环境
make dev

# 或
docker-compose -f docker-compose.dev.yml up -d
```

### 生产环境

```bash
# 启动生产环境
make prod

# 或
docker-compose up -d
```

## 最佳实践

### 安全

1. **强密码**: 使用至少16字符的强密码
2. **密钥管理**: 定期轮换JWT和加密密钥
3. **HTTPS**: 生产环境必须使用HTTPS
4. **防火墙**: 限制不必要的端口访问
5. **最小权限**: 使用非root用户运行服务

### 性能

1. **资源限制**: 合理配置CPU和内存限制
2. **连接池**: 优化数据库连接池配置
3. **缓存**: 启用Redis缓存
4. **CDN**: 静态资源使用CDN
5. **监控**: 定期监控服务性能

### 可靠性

1. **健康检查**: 配置服务健康检查
2. **自动重启**: 使用restart策略
3. **备份**: 定期自动备份数据
4. **日志**: 配置日志轮转
5. **监控**: 设置告警机制

### 维护

1. **更新**: 定期更新依赖和镜像
2. **清理**: 定期清理Docker资源
3. **备份**: 定期测试备份恢复
4. **监控**: 定期检查服务状态
5. **文档**: 保持文档更新

## 故障排查

### 常见问题

1. **端口被占用**
   - 修改.env中的端口配置
   - 或停止占用端口的服务

2. **容器无法启动**
   - 查看日志: `docker-compose logs <service>`
   - 检查配置: `docker-compose config`

3. **数据库连接失败**
   - 检查数据库状态: `docker-compose ps postgres`
   - 查看数据库日志: `docker-compose logs postgres`

4. **磁盘空间不足**
   - 清理Docker资源: `docker system prune -a`
   - 清理旧备份: `find backups -mtime +30 -delete`

### 调试命令

```bash
# 查看服务状态
docker-compose ps

# 查看日志
docker-compose logs -f <service>

# 进入容器
docker-compose exec <service> /bin/bash

# 重启服务
docker-compose restart <service>

# 查看资源使用
docker stats
```

## 更新日志

### v1.0.0 (2024-01-01)
- 初始版本
- 多阶段Docker构建
- 自动化部署脚本
- 备份恢复功能
- 监控脚本
- 完整文档

## 技术支持

如有问题，请：
1. 查看 [DEPLOYMENT.md](../DEPLOYMENT.md)
2. 查看 [QUICKSTART_DEPLOYMENT.md](../QUICKSTART_DEPLOYMENT.md)
3. 提交GitHub Issue
4. 联系技术支持团队

## 许可证

本项目采用 MIT 许可证。
