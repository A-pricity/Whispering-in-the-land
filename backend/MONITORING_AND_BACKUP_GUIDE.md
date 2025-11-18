# 监控与备份系统使用指南

本文档介绍诗词里的山河古诗文AI教辅备课平台的监控和备份系统的使用方法。

## 目录

1. [监控系统](#监控系统)
2. [数据库备份](#数据库备份)
3. [文件备份](#文件备份)
4. [定时任务配置](#定时任务配置)
5. [故障恢复](#故障恢复)

---

## 监控系统

### 1. Prometheus指标收集

系统集成了Prometheus客户端，自动收集以下指标：

#### HTTP请求指标
- `http_requests_total`: HTTP请求总数（按方法、端点、状态码分类）
- `http_request_duration_seconds`: HTTP请求耗时（按方法、端点分类）

#### AI服务指标
- `ai_requests_total`: AI服务请求总数（按服务商、功能类型、状态分类）
- `ai_request_duration_seconds`: AI请求耗时（按服务商、功能类型分类）
- `ai_token_usage_total`: AI Token使用总量（按服务商、功能类型分类）

#### 数据库指标
- `db_connections_active`: 活跃数据库连接数
- `db_query_duration_seconds`: 数据库查询耗时（按查询类型分类）

#### Redis指标
- `redis_operations_total`: Redis操作总数（按操作类型、状态分类）

#### 业务指标
- `users_total`: 用户总数（按角色分类）
- `classes_total`: 班级总数
- `poetry_total`: 诗词总数
- `quizzes_total`: 测验总数
- `celery_tasks_total`: Celery任务总数（按任务名、状态分类）

#### 访问指标端点

```bash
# 获取Prometheus格式的指标
curl http://localhost:8000/metrics
```

#### 配置Prometheus

在Prometheus配置文件中添加：

```yaml
scrape_configs:
  - job_name: 'poetry-platform'
    static_configs:
      - targets: ['localhost:8000']
    metrics_path: '/metrics'
    scrape_interval: 15s
```

### 2. 健康检查API

#### 基础健康检查

```bash
# 简单健康检查
curl http://localhost:8000/health

# 响应示例
{
  "status": "healthy",
  "app_name": "诗词里的山河古诗文AI教辅备课平台",
  "version": "1.0.0"
}
```

#### 详细健康检查

```bash
# 详细健康检查（包含所有组件状态）
curl http://localhost:8000/api/v1/monitoring/health/detailed

# 响应示例
{
  "status": "healthy",
  "timestamp": 1699999999.999,
  "components": {
    "database": {
      "status": "healthy",
      "latency_ms": 2.5
    },
    "redis": {
      "status": "healthy",
      "latency_ms": 1.2
    },
    "filesystem": {
      "status": "healthy",
      "upload_dir": "uploads"
    }
  }
}
```

### 3. AI服务健康监控

```bash
# 检查用户配置的AI服务状态（需要认证）
curl -H "Authorization: Bearer YOUR_TOKEN" \
  http://localhost:8000/api/v1/monitoring/ai-services

# 响应示例
{
  "status": "healthy",
  "total_keys": 3,
  "active_keys": 2,
  "services": [
    {
      "id": "uuid",
      "provider": "modelscope",
      "function_type": "text_generation",
      "name": "魔搭文本生成",
      "is_active": true,
      "status": "healthy",
      "latency_ms": 150.5
    },
    {
      "id": "uuid",
      "provider": "zhipu",
      "function_type": "image_generation",
      "name": "智谱图像生成",
      "is_active": true,
      "status": "healthy",
      "latency_ms": 200.3
    }
  ]
}
```

### 4. 系统统计信息

```bash
# 获取系统统计数据（需要认证）
curl -H "Authorization: Bearer YOUR_TOKEN" \
  http://localhost:8000/api/v1/monitoring/stats

# 响应示例
{
  "users": {
    "total": 150,
    "teachers": 30,
    "students": 118,
    "admins": 2
  },
  "classes": {
    "total": 25
  },
  "poetry": {
    "total": 500
  },
  "quizzes": {
    "total": 200,
    "completed": 1500
  }
}
```

---

## 数据库备份

### 1. 手动备份

```bash
# 创建数据库备份
python backup_database.py backup

# 指定保留天数（默认7天）
python backup_database.py backup --keep-days 14

# 指定备份目录
python backup_database.py backup --backup-dir /path/to/backups
```

### 2. 列出备份

```bash
# 查看所有数据库备份
python backup_database.py list

# 输出示例
Found 3 backup(s):
  2024-01-15 14:30:00 - 25.5MB - backups/database/backup_20240115_143000.sql.gz
  2024-01-14 14:30:00 - 24.8MB - backups/database/backup_20240114_143000.sql.gz
  2024-01-13 14:30:00 - 24.2MB - backups/database/backup_20240113_143000.sql.gz
```

### 3. 恢复备份

```bash
# 恢复数据库备份
python backup_database.py restore --file backups/database/backup_20240115_143000.sql.gz

# 警告：此操作会覆盖当前数据库！
```

### 4. 备份要求

- **PostgreSQL客户端工具**: 需要安装`pg_dump`和`psql`命令
- **权限**: 需要数据库用户具有备份和恢复权限
- **磁盘空间**: 确保备份目录有足够的磁盘空间

---

## 文件备份

### 1. 完整备份

```bash
# 创建完整文件备份（备份整个uploads目录）
python backup_files.py backup

# 指定保留天数（默认30天）
python backup_files.py backup --keep-days 60

# 指定源目录和备份目录
python backup_files.py backup --source uploads --backup-dir /path/to/backups
```

### 2. 增量备份

```bash
# 创建增量备份（仅备份修改过的文件）
python backup_files.py incremental

# 增量备份会自动检测上次备份后修改的文件
# 如果没有修改，则跳过备份
```

### 3. 列出备份

```bash
# 查看所有文件备份
python backup_files.py list

# 输出示例
Found 5 backup(s):
  [full        ] 2024-01-15 14:30:00 - 150.5MB - backups/files/files_backup_20240115_143000.tar.gz
  [incremental ] 2024-01-14 14:30:00 - 5.2MB - backups/files/files_incremental_20240114_143000.tar.gz
  [incremental ] 2024-01-13 14:30:00 - 3.8MB - backups/files/files_incremental_20240113_143000.tar.gz
```

### 4. 恢复备份

```bash
# 恢复文件备份到原目录
python backup_files.py restore --file backups/files/files_backup_20240115_143000.tar.gz

# 恢复到指定目录
python backup_files.py restore --file backups/files/files_backup_20240115_143000.tar.gz --restore-dir /path/to/restore

# 警告：此操作可能覆盖现有文件！
```

### 5. 验证备份

```bash
# 验证备份文件完整性
python backup_files.py verify --file backups/files/files_backup_20240115_143000.tar.gz

# 输出
Backup is valid
```

---

## 定时任务配置

### Linux/macOS (使用cron)

1. **赋予脚本执行权限**

```bash
chmod +x backend/cron_backup.sh
```

2. **编辑crontab**

```bash
crontab -e
```

3. **添加定时任务**

```bash
# 每天凌晨2点执行备份
0 2 * * * /path/to/backend/cron_backup.sh

# 每天凌晨2点执行数据库备份，凌晨3点执行文件备份
0 2 * * * cd /path/to/backend && python backup_database.py backup --keep-days 7
0 3 * * * cd /path/to/backend && python backup_files.py incremental --keep-days 30

# 每周一凌晨3点执行完整文件备份
0 3 * * 1 cd /path/to/backend && python backup_files.py backup --keep-days 30
```

4. **查看cron日志**

```bash
tail -f backend/logs/backup.log
```

### Windows (使用任务计划程序)

1. **打开任务计划程序**
   - 按 `Win + R`，输入 `taskschd.msc`

2. **创建基本任务**
   - 点击"创建基本任务"
   - 名称：`诗词平台数据库备份`
   - 触发器：每天
   - 时间：凌晨2:00
   - 操作：启动程序
   - 程序：`C:\path\to\backend\cron_backup.bat`

3. **高级设置**
   - 勾选"使用最高权限运行"
   - 配置：Windows 10

4. **查看任务历史**
   - 在任务计划程序中查看任务运行历史
   - 查看日志文件：`backend\logs\backup.log`

### Docker环境

在`docker-compose.yml`中添加备份服务：

```yaml
services:
  backup:
    build: ./backend
    command: sh -c "while true; do python backup_database.py backup && python backup_files.py incremental && sleep 86400; done"
    volumes:
      - ./backend:/app
      - ./backups:/app/backups
      - ./uploads:/app/uploads
    environment:
      - DATABASE_URL=${DATABASE_URL}
    depends_on:
      - db
      - redis
```

或使用cron容器：

```yaml
services:
  backup-cron:
    image: alpine:latest
    volumes:
      - ./backend:/app
      - ./backups:/backups
    command: sh -c "apk add --no-cache python3 py3-pip postgresql-client && pip3 install -r /app/requirements.txt && echo '0 2 * * * cd /app && python backup_database.py backup' | crontab - && crond -f"
```

---

## 故障恢复

### 数据库恢复流程

1. **停止应用服务**

```bash
# Docker环境
docker-compose stop backend celery

# 或直接停止进程
pkill -f "uvicorn main:app"
pkill -f "celery worker"
```

2. **恢复数据库**

```bash
# 列出可用备份
python backup_database.py list

# 选择要恢复的备份
python backup_database.py restore --file backups/database/backup_20240115_143000.sql.gz
```

3. **验证数据**

```bash
# 连接数据库验证
psql -h localhost -U postgres -d poetry_platform -c "SELECT COUNT(*) FROM users;"
```

4. **重启服务**

```bash
# Docker环境
docker-compose start backend celery

# 或手动启动
uvicorn main:app --host 0.0.0.0 --port 8000
celery -A tasks worker --loglevel=info
```

### 文件恢复流程

1. **停止应用服务**（同上）

2. **备份当前文件**（可选）

```bash
mv uploads uploads.backup.$(date +%Y%m%d_%H%M%S)
```

3. **恢复文件**

```bash
# 恢复完整备份
python backup_files.py restore --file backups/files/files_backup_20240115_143000.tar.gz

# 如果有增量备份，按时间顺序恢复
python backup_files.py restore --file backups/files/files_incremental_20240114_143000.tar.gz
python backup_files.py restore --file backups/files/files_incremental_20240115_143000.tar.gz
```

4. **验证文件**

```bash
# 检查文件数量和权限
ls -lR uploads/
```

5. **重启服务**（同上）

### 灾难恢复计划

1. **定期测试恢复流程**
   - 每月在测试环境执行一次完整恢复测试
   - 验证备份文件的完整性和可用性

2. **异地备份**
   - 将备份文件同步到远程存储（如OSS、S3）
   - 使用`rsync`或云存储工具

```bash
# 示例：同步到远程服务器
rsync -avz backups/ user@remote-server:/backups/poetry-platform/

# 示例：同步到阿里云OSS
ossutil cp -r backups/ oss://your-bucket/backups/
```

3. **监控备份状态**
   - 配置备份失败告警
   - 定期检查备份日志

4. **文档化恢复流程**
   - 记录详细的恢复步骤
   - 指定负责人和联系方式

---

## 最佳实践

### 备份策略

1. **3-2-1原则**
   - 保留3份数据副本
   - 使用2种不同的存储介质
   - 1份存储在异地

2. **备份频率**
   - 数据库：每天备份，保留7天
   - 文件：每周完整备份，每天增量备份，保留30天
   - 关键时刻（如重大更新前）：手动创建备份

3. **备份验证**
   - 定期验证备份文件完整性
   - 定期执行恢复测试

### 监控告警

1. **配置Prometheus告警规则**

```yaml
groups:
  - name: poetry-platform
    rules:
      - alert: HighErrorRate
        expr: rate(http_requests_total{status=~"5.."}[5m]) > 0.05
        for: 5m
        annotations:
          summary: "High error rate detected"
      
      - alert: DatabaseDown
        expr: up{job="poetry-platform"} == 0
        for: 1m
        annotations:
          summary: "Database is down"
      
      - alert: AIServiceDown
        expr: ai_requests_total{status="failed"} > 10
        for: 5m
        annotations:
          summary: "AI service experiencing issues"
```

2. **配置Grafana仪表板**
   - 导入Prometheus数据源
   - 创建可视化面板
   - 设置告警通知

### 安全建议

1. **备份加密**
   - 对敏感备份文件进行加密
   - 使用GPG或其他加密工具

```bash
# 加密备份
gpg --encrypt --recipient your-email@example.com backup_file.sql.gz

# 解密备份
gpg --decrypt backup_file.sql.gz.gpg > backup_file.sql.gz
```

2. **访问控制**
   - 限制备份文件的访问权限
   - 使用专用备份账户

```bash
chmod 600 backups/database/*.sql.gz
chown backup-user:backup-group backups/
```

3. **审计日志**
   - 记录所有备份和恢复操作
   - 定期审查日志文件

---

## 故障排查

### 常见问题

1. **pg_dump命令未找到**
   - 安装PostgreSQL客户端工具
   - Ubuntu/Debian: `sudo apt-get install postgresql-client`
   - CentOS/RHEL: `sudo yum install postgresql`
   - macOS: `brew install postgresql`

2. **权限不足**
   - 确保数据库用户有备份权限
   - 确保备份目录可写

3. **磁盘空间不足**
   - 清理旧备份文件
   - 增加磁盘空间
   - 调整备份保留策略

4. **备份超时**
   - 增加超时时间
   - 优化数据库性能
   - 考虑分表备份

### 获取帮助

- 查看日志文件：`backend/logs/backup.log`
- 查看应用日志：`backend/logs/app.log`
- 联系系统管理员

---

## 总结

本监控与备份系统提供了：

✅ **完善的监控指标**：Prometheus集成，实时监控系统状态  
✅ **自动化备份**：支持数据库和文件的自动备份  
✅ **灵活的恢复**：快速恢复数据和文件  
✅ **健康检查**：多层次的健康检查API  
✅ **AI服务监控**：实时监控AI服务可用性  

定期检查监控指标和备份状态，确保系统稳定运行！
