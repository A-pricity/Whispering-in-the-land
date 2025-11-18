# 监控与备份快速参考

## 监控端点

```bash
# 基础健康检查
curl http://localhost:8000/health

# 详细健康检查
curl http://localhost:8000/api/v1/monitoring/health/detailed

# Prometheus指标
curl http://localhost:8000/metrics

# AI服务监控（需要认证）
curl -H "Authorization: Bearer TOKEN" \
  http://localhost:8000/api/v1/monitoring/ai-services

# 系统统计（需要认证）
curl -H "Authorization: Bearer TOKEN" \
  http://localhost:8000/api/v1/monitoring/stats
```

## 数据库备份

```bash
# 创建备份
python backup_database.py backup --keep-days 7

# 列出备份
python backup_database.py list

# 恢复备份
python backup_database.py restore --file backups/database/backup_YYYYMMDD_HHMMSS.sql.gz
```

## 文件备份

```bash
# 完整备份
python backup_files.py backup --keep-days 30

# 增量备份
python backup_files.py incremental --keep-days 30

# 列出备份
python backup_files.py list

# 验证备份
python backup_files.py verify --file backups/files/files_backup_YYYYMMDD_HHMMSS.tar.gz

# 恢复备份
python backup_files.py restore --file backups/files/files_backup_YYYYMMDD_HHMMSS.tar.gz
```

## 定时任务

### Linux/macOS

```bash
# 编辑crontab
crontab -e

# 添加定时任务（每天凌晨2点）
0 2 * * * /path/to/backend/cron_backup.sh
```

### Windows

1. 打开任务计划程序：`Win + R` → `taskschd.msc`
2. 创建基本任务
3. 触发器：每天凌晨2:00
4. 操作：启动程序 `C:\path\to\backend\cron_backup.bat`

## 快速设置

### Linux/macOS

```bash
cd backend
chmod +x setup_monitoring.sh cron_backup.sh
./setup_monitoring.sh
```

### Windows

```cmd
cd backend
setup_monitoring.bat
```

## Prometheus配置

```yaml
scrape_configs:
  - job_name: 'poetry-platform'
    static_configs:
      - targets: ['localhost:8000']
    metrics_path: '/metrics'
    scrape_interval: 15s
```

## 故障恢复

### 数据库恢复

```bash
# 1. 停止服务
docker-compose stop backend celery

# 2. 恢复备份
python backup_database.py restore --file backup_file.sql.gz

# 3. 重启服务
docker-compose start backend celery
```

### 文件恢复

```bash
# 1. 停止服务
docker-compose stop backend

# 2. 恢复备份
python backup_files.py restore --file backup_file.tar.gz

# 3. 重启服务
docker-compose start backend
```

## 验证安装

```bash
# 运行验证脚本
python verify_monitoring.py
```

## 查看日志

```bash
# 应用日志
tail -f logs/app.log

# 备份日志
tail -f logs/backup.log
```

## 常用指标

- `http_requests_total` - HTTP请求总数
- `ai_requests_total` - AI请求总数
- `users_total` - 用户总数
- `classes_total` - 班级总数
- `poetry_total` - 诗词总数

## 获取帮助

详细文档：`MONITORING_AND_BACKUP_GUIDE.md`
