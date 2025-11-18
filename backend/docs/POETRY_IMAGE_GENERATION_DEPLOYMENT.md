# 诗词意境图像生成功能 - 生产环境配置指南

## 目录

1. [环境变量配置](#1-环境变量配置)
2. [Celery Worker配置](#2-celery-worker配置)
3. [Redis缓存配置](#3-redis缓存配置)
4. [监控和日志配置](#4-监控和日志配置)
5. [性能优化配置](#5-性能优化配置)
6. [安全配置](#6-安全配置)
7. [部署检查清单](#7-部署检查清单)

---

## 1. 环境变量配置

### 1.1 基础配置

在 `.env` 文件中添加以下配置：

```bash
# ==================== 图像生成功能配置 ====================

# Celery队列配置
IMAGE_GENERATION_QUEUE=image_generation
IMAGE_GENERATION_CONCURRENCY=5
IMAGE_GENERATION_TIMEOUT=300

# 任务重试配置
IMAGE_GENERATION_MAX_RETRIES=3
IMAGE_GENERATION_RETRY_DELAY=60

# 图像存储配置
IMAGE_STORAGE_PATH=uploads/poetry_images
IMAGE_STORAGE_MAX_SIZE=10485760  # 10MB
IMAGE_CDN_URL=https://cdn.example.com

# 缓存配置
PROMPT_CACHE_TTL=3600  # 提示词缓存时间（秒）
IMAGE_CACHE_TTL=86400  # 图像URL缓存时间（秒）
TASK_STATUS_CACHE_TTL=300  # 任务状态缓存时间（秒）

# 速率限制配置
IMAGE_GENERATION_RATE_LIMIT=10  # 每小时生成次数限制
IMAGE_GENERATION_RATE_WINDOW=3600  # 速率限制时间窗口（秒）

# AI服务商配置
MODELSCOPE_API_ENDPOINT=https://dashscope.aliyuncs.com
MODELSCOPE_DEFAULT_MODEL=wanx-v1
MODELSCOPE_TIMEOUT=120

ZHIPU_API_ENDPOINT=https://open.bigmodel.cn
ZHIPU_DEFAULT_MODEL=cogview-3
ZHIPU_TIMEOUT=120

OPENAI_API_ENDPOINT=https://api.openai.com
OPENAI_DEFAULT_MODEL=dall-e-3
OPENAI_TIMEOUT=120

# 内容审核配置
CONTENT_MODERATION_ENABLED=true
CONTENT_MODERATION_STRICT_MODE=false

# 监控配置
ENABLE_IMAGE_GENERATION_METRICS=true
METRICS_EXPORT_INTERVAL=60
```

### 1.2 开发环境配置

```bash
# .env.development
DEBUG=true
IMAGE_GENERATION_CONCURRENCY=2
IMAGE_GENERATION_TIMEOUT=600
CONTENT_MODERATION_ENABLED=false
```

### 1.3 生产环境配置

```bash
# .env.production
DEBUG=false
IMAGE_GENERATION_CONCURRENCY=10
IMAGE_GENERATION_TIMEOUT=300
CONTENT_MODERATION_ENABLED=true
CONTENT_MODERATION_STRICT_MODE=true

# 使用CDN
IMAGE_CDN_URL=https://cdn.yourdomain.com

# 启用所有监控
ENABLE_IMAGE_GENERATION_METRICS=true
```


---

## 2. Celery Worker配置

### 2.1 启动图像生成专用Worker

创建启动脚本 `start_image_worker.sh`:

```bash
#!/bin/bash

# 图像生成专用Worker启动脚本

# 设置环境变量
export PYTHONPATH="${PYTHONPATH}:$(pwd)"
source venv/bin/activate

# 启动Worker
celery -A tasks worker \
    --queue=image_generation \
    --concurrency=10 \
    --loglevel=info \
    --logfile=logs/image_worker.log \
    --pidfile=logs/image_worker.pid \
    --max-tasks-per-child=100 \
    --time-limit=300 \
    --soft-time-limit=280 \
    --pool=prefork \
    --autoscale=10,3 \
    --without-gossip \
    --without-mingle \
    --without-heartbeat

echo "Image generation worker started"
```

Windows版本 `start_image_worker.bat`:

```batch
@echo off
REM 图像生成专用Worker启动脚本

REM 激活虚拟环境
call venv\Scripts\activate.bat

REM 启动Worker
celery -A tasks worker ^
    --queue=image_generation ^
    --concurrency=5 ^
    --loglevel=info ^
    --logfile=logs\image_worker.log ^
    --pidfile=logs\image_worker.pid ^
    --max-tasks-per-child=100 ^
    --time-limit=300 ^
    --soft-time-limit=280 ^
    --pool=solo

echo Image generation worker started
pause
```

### 2.2 Celery配置文件

在 `celery_config.py` 中添加：

```python
# celery_config.py

from kombu import Queue, Exchange

# 队列配置
task_queues = (
    Queue(
        'image_generation',
        Exchange('image_generation'),
        routing_key='image_generation',
        queue_arguments={'x-max-priority': 10}
    ),
)

# 路由配置
task_routes = {
    'image_generation_tasks.generate_poetry_image_task': {
        'queue': 'image_generation',
        'routing_key': 'image_generation',
        'priority': 5
    },
}

# Worker配置
worker_prefetch_multiplier = 1
worker_max_tasks_per_child = 100
worker_disable_rate_limits = False

# 任务配置
task_acks_late = True
task_reject_on_worker_lost = True
task_track_started = True

# 结果后端配置
result_backend = 'redis://localhost:6379/1'
result_expires = 3600

# 时间限制
task_time_limit = 300  # 5分钟硬限制
task_soft_time_limit = 280  # 4分40秒软限制

# 重试配置
task_autoretry_for = (Exception,)
task_retry_kwargs = {'max_retries': 3}
task_retry_backoff = True
task_retry_backoff_max = 600
task_retry_jitter = True
```

### 2.3 Supervisor配置（推荐用于生产环境）

创建 `/etc/supervisor/conf.d/image_worker.conf`:

```ini
[program:image_worker]
command=/path/to/venv/bin/celery -A tasks worker --queue=image_generation --concurrency=10 --loglevel=info
directory=/path/to/backend
user=www-data
numprocs=1
stdout_logfile=/var/log/supervisor/image_worker.log
stderr_logfile=/var/log/supervisor/image_worker_error.log
autostart=true
autorestart=true
startsecs=10
stopwaitsecs=600
stopasgroup=true
killasgroup=true
priority=999
```

启动和管理：

```bash
# 重新加载配置
sudo supervisorctl reread
sudo supervisorctl update

# 启动Worker
sudo supervisorctl start image_worker

# 查看状态
sudo supervisorctl status image_worker

# 重启Worker
sudo supervisorctl restart image_worker

# 停止Worker
sudo supervisorctl stop image_worker
```

### 2.4 systemd服务配置（替代方案）

创建 `/etc/systemd/system/image-worker.service`:

```ini
[Unit]
Description=Poetry Image Generation Celery Worker
After=network.target redis.service postgresql.service

[Service]
Type=forking
User=www-data
Group=www-data
WorkingDirectory=/path/to/backend
Environment="PATH=/path/to/venv/bin"
ExecStart=/path/to/venv/bin/celery -A tasks worker \
    --queue=image_generation \
    --concurrency=10 \
    --loglevel=info \
    --pidfile=/var/run/celery/image_worker.pid \
    --logfile=/var/log/celery/image_worker.log
ExecStop=/bin/kill -s TERM $MAINPID
Restart=always
RestartSec=10s

[Install]
WantedBy=multi-user.target
```

管理服务：

```bash
# 启用服务
sudo systemctl enable image-worker

# 启动服务
sudo systemctl start image-worker

# 查看状态
sudo systemctl status image-worker

# 重启服务
sudo systemctl restart image-worker

# 查看日志
sudo journalctl -u image-worker -f
```


---

## 3. Redis缓存配置

### 3.1 Redis安装和配置

**安装Redis** (Ubuntu/Debian):

```bash
sudo apt update
sudo apt install redis-server
```

**配置Redis** (`/etc/redis/redis.conf`):

```conf
# 基础配置
bind 127.0.0.1
port 6379
daemonize yes
pidfile /var/run/redis/redis-server.pid

# 内存配置
maxmemory 2gb
maxmemory-policy allkeys-lru

# 持久化配置
save 900 1
save 300 10
save 60 10000
appendonly yes
appendfilename "appendonly.aof"

# 日志配置
loglevel notice
logfile /var/log/redis/redis-server.log

# 性能优化
tcp-backlog 511
timeout 0
tcp-keepalive 300
```

**启动Redis**:

```bash
sudo systemctl start redis-server
sudo systemctl enable redis-server
sudo systemctl status redis-server
```

### 3.2 Redis连接配置

在 `redis_client.py` 中配置连接池：

```python
# redis_client.py

import redis
from redis.connection import ConnectionPool
import os

# Redis连接池配置
redis_pool = ConnectionPool(
    host=os.getenv('REDIS_HOST', 'localhost'),
    port=int(os.getenv('REDIS_PORT', 6379)),
    db=int(os.getenv('REDIS_DB', 0)),
    password=os.getenv('REDIS_PASSWORD', None),
    max_connections=50,
    socket_timeout=5,
    socket_connect_timeout=5,
    socket_keepalive=True,
    health_check_interval=30,
    decode_responses=True
)

# Redis客户端
redis_client = redis.Redis(connection_pool=redis_pool)

# 测试连接
try:
    redis_client.ping()
    print("Redis connection successful")
except redis.ConnectionError as e:
    print(f"Redis connection failed: {e}")
```

### 3.3 缓存键命名规范

```python
# 缓存键前缀
CACHE_PREFIX = "poetry_image"

# 缓存键格式
PROMPT_CACHE_KEY = f"{CACHE_PREFIX}:prompt:{{poetry_id}}:{{params_hash}}"
IMAGE_CACHE_KEY = f"{CACHE_PREFIX}:image:{{image_id}}"
TASK_STATUS_CACHE_KEY = f"{CACHE_PREFIX}:task:{{task_id}}"
USER_RATE_LIMIT_KEY = f"{CACHE_PREFIX}:rate_limit:{{user_id}}"
```

### 3.4 缓存管理脚本

创建 `scripts/clear_cache.py`:

```python
#!/usr/bin/env python3
"""清理图像生成相关缓存"""

import redis
import sys

redis_client = redis.Redis(host='localhost', port=6379, db=0, decode_responses=True)

def clear_all_cache():
    """清理所有图像生成缓存"""
    pattern = "poetry_image:*"
    keys = redis_client.keys(pattern)
    if keys:
        redis_client.delete(*keys)
        print(f"Cleared {len(keys)} cache keys")
    else:
        print("No cache keys found")

def clear_prompt_cache():
    """清理提示词缓存"""
    pattern = "poetry_image:prompt:*"
    keys = redis_client.keys(pattern)
    if keys:
        redis_client.delete(*keys)
        print(f"Cleared {len(keys)} prompt cache keys")
    else:
        print("No prompt cache keys found")

def clear_task_cache():
    """清理任务状态缓存"""
    pattern = "poetry_image:task:*"
    keys = redis_client.keys(pattern)
    if keys:
        redis_client.delete(*keys)
        print(f"Cleared {len(keys)} task cache keys")
    else:
        print("No task cache keys found")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python clear_cache.py [all|prompt|task]")
        sys.exit(1)
    
    cache_type = sys.argv[1]
    
    if cache_type == "all":
        clear_all_cache()
    elif cache_type == "prompt":
        clear_prompt_cache()
    elif cache_type == "task":
        clear_task_cache()
    else:
        print(f"Unknown cache type: {cache_type}")
        sys.exit(1)
```

---

## 4. 监控和日志配置

### 4.1 日志配置

在 `logging_config.py` 中配置：

```python
# logging_config.py

import logging
import logging.handlers
import os
from datetime import datetime

# 日志目录
LOG_DIR = "logs"
os.makedirs(LOG_DIR, exist_ok=True)

# 日志格式
LOG_FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
DATE_FORMAT = "%Y-%m-%d %H:%M:%S"

# 配置图像生成日志
image_logger = logging.getLogger("image_generation")
image_logger.setLevel(logging.INFO)

# 文件处理器（按日期轮转）
file_handler = logging.handlers.TimedRotatingFileHandler(
    filename=os.path.join(LOG_DIR, "image_generation.log"),
    when="midnight",
    interval=1,
    backupCount=30,
    encoding="utf-8"
)
file_handler.setFormatter(logging.Formatter(LOG_FORMAT, DATE_FORMAT))
image_logger.addHandler(file_handler)

# 错误日志单独记录
error_handler = logging.handlers.TimedRotatingFileHandler(
    filename=os.path.join(LOG_DIR, "image_generation_error.log"),
    when="midnight",
    interval=1,
    backupCount=30,
    encoding="utf-8"
)
error_handler.setLevel(logging.ERROR)
error_handler.setFormatter(logging.Formatter(LOG_FORMAT, DATE_FORMAT))
image_logger.addHandler(error_handler)

# 控制台处理器（开发环境）
if os.getenv("DEBUG", "false").lower() == "true":
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(logging.Formatter(LOG_FORMAT, DATE_FORMAT))
    image_logger.addHandler(console_handler)
```

### 4.2 监控指标配置

创建 `monitoring/image_metrics.py`:

```python
# monitoring/image_metrics.py

from prometheus_client import Counter, Histogram, Gauge
import time

# 图像生成计数器
image_generation_total = Counter(
    'image_generation_total',
    'Total number of image generation requests',
    ['provider', 'generation_type', 'status']
)

# 图像生成耗时
image_generation_duration = Histogram(
    'image_generation_duration_seconds',
    'Image generation duration in seconds',
    ['provider', 'generation_type'],
    buckets=[10, 30, 60, 120, 300, 600]
)

# 当前处理中的任务数
image_generation_in_progress = Gauge(
    'image_generation_in_progress',
    'Number of image generation tasks in progress',
    ['provider']
)

# API调用失败计数
api_call_failures = Counter(
    'image_generation_api_failures_total',
    'Total number of API call failures',
    ['provider', 'error_type']
)

# 缓存命中率
cache_hits = Counter(
    'image_generation_cache_hits_total',
    'Total number of cache hits',
    ['cache_type']
)

cache_misses = Counter(
    'image_generation_cache_misses_total',
    'Total number of cache misses',
    ['cache_type']
)

# 使用示例
def record_generation_metrics(provider, generation_type, duration, status):
    """记录图像生成指标"""
    image_generation_total.labels(
        provider=provider,
        generation_type=generation_type,
        status=status
    ).inc()
    
    if status == 'success':
        image_generation_duration.labels(
            provider=provider,
            generation_type=generation_type
        ).observe(duration)
```


### 4.3 Prometheus配置

创建 `prometheus.yml`:

```yaml
global:
  scrape_interval: 15s
  evaluation_interval: 15s

scrape_configs:
  - job_name: 'poetry_platform'
    static_configs:
      - targets: ['localhost:8000']
    metrics_path: '/metrics'
```

### 4.4 Grafana仪表板配置

导入仪表板JSON配置 `grafana_dashboard.json`:

```json
{
  "dashboard": {
    "title": "Poetry Image Generation Metrics",
    "panels": [
      {
        "title": "Generation Success Rate",
        "targets": [
          {
            "expr": "rate(image_generation_total{status=\"success\"}[5m]) / rate(image_generation_total[5m])"
          }
        ]
      },
      {
        "title": "Average Generation Time",
        "targets": [
          {
            "expr": "rate(image_generation_duration_seconds_sum[5m]) / rate(image_generation_duration_seconds_count[5m])"
          }
        ]
      },
      {
        "title": "Tasks In Progress",
        "targets": [
          {
            "expr": "image_generation_in_progress"
          }
        ]
      },
      {
        "title": "API Failure Rate",
        "targets": [
          {
            "expr": "rate(image_generation_api_failures_total[5m])"
          }
        ]
      }
    ]
  }
}
```

### 4.5 告警规则配置

创建 `alert_rules.yml`:

```yaml
groups:
  - name: image_generation_alerts
    interval: 30s
    rules:
      # 失败率告警
      - alert: HighImageGenerationFailureRate
        expr: |
          rate(image_generation_total{status="failed"}[5m]) 
          / rate(image_generation_total[5m]) > 0.1
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "High image generation failure rate"
          description: "Image generation failure rate is {{ $value | humanizePercentage }}"

      # 延迟告警
      - alert: SlowImageGeneration
        expr: |
          histogram_quantile(0.95, 
            rate(image_generation_duration_seconds_bucket[5m])
          ) > 120
        for: 10m
        labels:
          severity: warning
        annotations:
          summary: "Slow image generation"
          description: "95th percentile generation time is {{ $value }}s"

      # 队列积压告警
      - alert: ImageGenerationQueueBacklog
        expr: image_generation_in_progress > 50
        for: 15m
        labels:
          severity: critical
        annotations:
          summary: "Image generation queue backlog"
          description: "{{ $value }} tasks are waiting in queue"

      # Redis连接告警
      - alert: RedisConnectionFailure
        expr: redis_up == 0
        for: 1m
        labels:
          severity: critical
        annotations:
          summary: "Redis connection failure"
          description: "Cannot connect to Redis"
```

---

## 5. 性能优化配置

### 5.1 数据库索引优化

执行以下SQL创建必要的索引：

```sql
-- 图像查询优化索引
CREATE INDEX idx_poetry_images_user_poetry 
ON poetry_images(user_id, poetry_id);

CREATE INDEX idx_poetry_images_type_created 
ON poetry_images(generation_type, created_at DESC);

CREATE INDEX idx_poetry_images_style 
ON poetry_images(style);

CREATE INDEX idx_poetry_images_parent 
ON poetry_images(parent_image_id) 
WHERE parent_image_id IS NOT NULL;

-- 任务查询优化索引
CREATE INDEX idx_image_tasks_status_created 
ON image_generation_tasks(status, created_at DESC);

CREATE INDEX idx_image_tasks_user_status 
ON image_generation_tasks(user_id, status);

CREATE INDEX idx_image_tasks_celery_id 
ON image_generation_tasks(celery_task_id);

-- 分析表统计信息
ANALYZE poetry_images;
ANALYZE image_generation_tasks;
```

### 5.2 PostgreSQL配置优化

在 `postgresql.conf` 中优化配置：

```conf
# 内存配置
shared_buffers = 256MB
effective_cache_size = 1GB
maintenance_work_mem = 64MB
work_mem = 16MB

# 连接配置
max_connections = 100

# 查询优化
random_page_cost = 1.1
effective_io_concurrency = 200

# WAL配置
wal_buffers = 16MB
min_wal_size = 1GB
max_wal_size = 4GB

# 检查点配置
checkpoint_completion_target = 0.9
```

### 5.3 Nginx配置优化

创建 `nginx_image_generation.conf`:

```nginx
# 图像生成API配置
location /api/poetry-images {
    # 代理配置
    proxy_pass http://backend:8000;
    proxy_http_version 1.1;
    
    # 超时配置（图像生成可能需要较长时间）
    proxy_connect_timeout 10s;
    proxy_send_timeout 300s;
    proxy_read_timeout 300s;
    
    # 缓冲配置
    proxy_buffering on;
    proxy_buffer_size 4k;
    proxy_buffers 8 4k;
    proxy_busy_buffers_size 8k;
    
    # 请求头配置
    proxy_set_header Host $host;
    proxy_set_header X-Real-IP $remote_addr;
    proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    proxy_set_header X-Forwarded-Proto $scheme;
    
    # 限流配置
    limit_req zone=api_limit burst=10 nodelay;
    limit_req_status 429;
}

# WebSocket配置
location /ws {
    proxy_pass http://backend:8000;
    proxy_http_version 1.1;
    proxy_set_header Upgrade $http_upgrade;
    proxy_set_header Connection "upgrade";
    proxy_set_header Host $host;
    proxy_set_header X-Real-IP $remote_addr;
    
    # WebSocket超时配置
    proxy_connect_timeout 7d;
    proxy_send_timeout 7d;
    proxy_read_timeout 7d;
}

# 静态图像文件配置
location /uploads/poetry_images {
    alias /path/to/uploads/poetry_images;
    
    # 缓存配置
    expires 30d;
    add_header Cache-Control "public, immutable";
    
    # 压缩配置
    gzip on;
    gzip_types image/jpeg image/png;
    gzip_comp_level 6;
    
    # 访问控制
    valid_referers none blocked server_names *.yourdomain.com;
    if ($invalid_referer) {
        return 403;
    }
}

# 限流区域定义
limit_req_zone $binary_remote_addr zone=api_limit:10m rate=10r/m;
```

### 5.4 应用层缓存配置

在 `config.py` 中配置应用层缓存：

```python
# config.py

from functools import lru_cache
import os

class CacheConfig:
    """缓存配置"""
    
    # 提示词缓存
    PROMPT_CACHE_ENABLED = True
    PROMPT_CACHE_TTL = int(os.getenv('PROMPT_CACHE_TTL', 3600))
    PROMPT_CACHE_MAX_SIZE = 1000
    
    # 图像URL缓存
    IMAGE_CACHE_ENABLED = True
    IMAGE_CACHE_TTL = int(os.getenv('IMAGE_CACHE_TTL', 86400))
    
    # 任务状态缓存
    TASK_STATUS_CACHE_ENABLED = True
    TASK_STATUS_CACHE_TTL = int(os.getenv('TASK_STATUS_CACHE_TTL', 300))
    
    # 用户配置缓存
    USER_CONFIG_CACHE_TTL = 3600
    
    @staticmethod
    @lru_cache(maxsize=100)
    def get_provider_config(provider: str):
        """获取服务商配置（带缓存）"""
        # 实现配置获取逻辑
        pass
```

---

## 6. 安全配置

### 6.1 API密钥加密

确保加密密钥安全配置：

```bash
# 生成加密密钥
python backend/generate_encryption_key.py

# 将密钥添加到环境变量
export ENCRYPTION_KEY="your-generated-key"

# 或添加到.env文件
echo "ENCRYPTION_KEY=your-generated-key" >> .env
```

### 6.2 速率限制配置

在 `rate_limits.py` 中配置：

```python
# rate_limits.py

from fastapi import Request, HTTPException
from redis_client import redis_client
import time

class ImageGenerationRateLimiter:
    """图像生成速率限制器"""
    
    def __init__(self, max_requests=10, window=3600):
        self.max_requests = max_requests
        self.window = window
    
    async def check_rate_limit(self, user_id: str):
        """检查速率限制"""
        key = f"poetry_image:rate_limit:{user_id}"
        current = redis_client.get(key)
        
        if current is None:
            redis_client.setex(key, self.window, 1)
            return True
        
        current = int(current)
        if current >= self.max_requests:
            raise HTTPException(
                status_code=429,
                detail=f"Rate limit exceeded. Maximum {self.max_requests} requests per hour."
            )
        
        redis_client.incr(key)
        return True
```

### 6.3 内容安全配置

在 `content_moderation_config.py` 中配置：

```python
# content_moderation_config.py

class ContentModerationConfig:
    """内容审核配置"""
    
    # 启用审核
    ENABLED = True
    
    # 审核模式
    STRICT_MODE = True  # 严格模式
    
    # 敏感词列表
    SENSITIVE_WORDS = [
        # 添加需要过滤的敏感词
    ]
    
    # 审核服务配置
    MODERATION_SERVICE_URL = "https://moderation-api.example.com"
    MODERATION_API_KEY = os.getenv("MODERATION_API_KEY")
    
    # 审核超时
    MODERATION_TIMEOUT = 10
```

### 6.4 CORS配置

在 `main.py` 中配置CORS：

```python
# main.py

from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "https://yourdomain.com",
        "https://www.yourdomain.com"
    ],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "PATCH"],
    allow_headers=["*"],
    max_age=3600
)
```


---

## 7. 部署检查清单

### 7.1 部署前检查

**环境配置**:
- [ ] 所有环境变量已正确配置
- [ ] 加密密钥已生成并安全存储
- [ ] 数据库连接配置正确
- [ ] Redis连接配置正确

**依赖安装**:
- [ ] Python依赖已安装 (`pip install -r requirements.txt`)
- [ ] Redis已安装并运行
- [ ] PostgreSQL已安装并运行
- [ ] Celery已正确配置

**数据库准备**:
- [ ] 数据库迁移已执行
- [ ] 必要的索引已创建
- [ ] 数据库权限已正确配置

**文件系统**:
- [ ] 图像存储目录已创建并有写权限
- [ ] 日志目录已创建并有写权限
- [ ] 临时文件目录已创建

**服务配置**:
- [ ] Celery Worker已配置并启动
- [ ] Nginx已配置并重启
- [ ] 防火墙规则已配置
- [ ] SSL证书已配置（生产环境）

### 7.2 功能测试

**基础功能**:
- [ ] 用户可以配置API密钥
- [ ] 用户可以生成图像
- [ ] WebSocket实时通知正常工作
- [ ] 图像可以正常下载

**高级功能**:
- [ ] 图像微调功能正常
- [ ] 图像局部重绘功能正常
- [ ] 版本管理功能正常
- [ ] 图像分享功能正常（教师）

**性能测试**:
- [ ] 单个图像生成时间在预期范围内
- [ ] 并发生成测试通过
- [ ] 缓存功能正常工作
- [ ] 速率限制正常工作

**错误处理**:
- [ ] API密钥错误时有正确提示
- [ ] 生成失败时有重试机制
- [ ] 超时处理正常
- [ ] 错误日志正常记录

### 7.3 监控检查

**日志**:
- [ ] 应用日志正常写入
- [ ] 错误日志正常写入
- [ ] Celery Worker日志正常
- [ ] 日志轮转配置正确

**指标**:
- [ ] Prometheus指标正常导出
- [ ] Grafana仪表板正常显示
- [ ] 告警规则已配置
- [ ] 告警通知渠道已配置

**健康检查**:
- [ ] 应用健康检查端点正常
- [ ] Redis健康检查正常
- [ ] PostgreSQL健康检查正常
- [ ] Celery Worker健康检查正常

### 7.4 安全检查

**认证授权**:
- [ ] JWT认证正常工作
- [ ] 权限控制正确实施
- [ ] API密钥加密存储
- [ ] 敏感信息不在日志中

**网络安全**:
- [ ] HTTPS已启用（生产环境）
- [ ] CORS配置正确
- [ ] 速率限制已启用
- [ ] 防火墙规则正确

**数据安全**:
- [ ] 数据库连接加密
- [ ] API密钥加密存储
- [ ] 用户数据隔离正确
- [ ] 备份策略已实施

### 7.5 性能优化检查

**数据库**:
- [ ] 索引已创建
- [ ] 查询性能已优化
- [ ] 连接池配置合理
- [ ] 慢查询日志已启用

**缓存**:
- [ ] Redis缓存正常工作
- [ ] 缓存命中率符合预期
- [ ] 缓存过期策略合理
- [ ] 缓存键命名规范

**应用**:
- [ ] Worker并发数配置合理
- [ ] 任务超时配置合理
- [ ] 内存使用在正常范围
- [ ] CPU使用在正常范围

### 7.6 文档检查

**技术文档**:
- [ ] API文档已更新
- [ ] 部署文档已更新
- [ ] 配置说明已完善
- [ ] 故障排查指南已准备

**用户文档**:
- [ ] 用户使用指南已准备
- [ ] 常见问题已整理
- [ ] 教程视频已录制（可选）
- [ ] 帮助中心已更新

---

## 8. 故障排查

### 8.1 常见问题

**问题1：Celery Worker无法启动**

可能原因：
- Redis连接失败
- 环境变量未正确设置
- 依赖包未安装

解决方法：
```bash
# 检查Redis连接
redis-cli ping

# 检查环境变量
env | grep IMAGE_GENERATION

# 重新安装依赖
pip install -r requirements.txt

# 查看详细错误日志
celery -A tasks worker --loglevel=debug
```

**问题2：图像生成失败**

可能原因：
- API密钥无效
- 网络连接问题
- AI服务暂时不可用

解决方法：
```bash
# 检查API密钥配置
python backend/debug_api_key.py

# 测试网络连接
curl -I https://dashscope.aliyuncs.com

# 查看错误日志
tail -f logs/image_generation_error.log
```

**问题3：WebSocket连接失败**

可能原因：
- Nginx配置错误
- 防火墙阻止
- JWT token无效

解决方法：
```bash
# 检查Nginx配置
nginx -t

# 检查防火墙
sudo ufw status

# 测试WebSocket连接
wscat -c ws://localhost:8000/ws/user_id?token=your_token
```

**问题4：缓存不工作**

可能原因：
- Redis连接失败
- 缓存配置错误
- 缓存键冲突

解决方法：
```bash
# 检查Redis状态
redis-cli info

# 查看缓存键
redis-cli keys "poetry_image:*"

# 清理缓存
python scripts/clear_cache.py all
```

### 8.2 性能问题排查

**生成速度慢**:
```bash
# 检查Worker负载
celery -A tasks inspect active

# 检查队列长度
celery -A tasks inspect reserved

# 查看任务统计
celery -A tasks inspect stats
```

**内存使用高**:
```bash
# 检查进程内存
ps aux | grep celery

# 检查Redis内存
redis-cli info memory

# 重启Worker
sudo supervisorctl restart image_worker
```

**数据库查询慢**:
```sql
-- 查看慢查询
SELECT * FROM pg_stat_statements 
ORDER BY mean_exec_time DESC 
LIMIT 10;

-- 分析查询计划
EXPLAIN ANALYZE 
SELECT * FROM poetry_images 
WHERE user_id = 'xxx';
```

### 8.3 日志分析

**查看实时日志**:
```bash
# 应用日志
tail -f logs/image_generation.log

# 错误日志
tail -f logs/image_generation_error.log

# Worker日志
tail -f logs/image_worker.log

# Nginx日志
tail -f /var/log/nginx/access.log
```

**日志分析工具**:
```bash
# 统计错误类型
grep "ERROR" logs/image_generation_error.log | \
  awk '{print $NF}' | sort | uniq -c | sort -rn

# 统计生成成功率
grep "generation" logs/image_generation.log | \
  grep -c "completed"

# 分析响应时间
grep "duration" logs/image_generation.log | \
  awk '{sum+=$NF; count++} END {print sum/count}'
```

---

## 9. 维护建议

### 9.1 日常维护

**每日检查**:
- 检查服务状态
- 查看错误日志
- 监控资源使用
- 检查告警信息

**每周维护**:
- 清理过期缓存
- 分析性能指标
- 检查磁盘空间
- 更新依赖包（如有安全更新）

**每月维护**:
- 数据库优化（VACUUM、ANALYZE）
- 日志归档
- 备份验证
- 性能测试

### 9.2 备份策略

**数据库备份**:
```bash
# 每日备份脚本
#!/bin/bash
DATE=$(date +%Y%m%d)
pg_dump poetry_platform > /backups/db_$DATE.sql
gzip /backups/db_$DATE.sql

# 保留最近30天的备份
find /backups -name "db_*.sql.gz" -mtime +30 -delete
```

**图像文件备份**:
```bash
# 每周备份脚本
#!/bin/bash
DATE=$(date +%Y%m%d)
tar -czf /backups/images_$DATE.tar.gz /path/to/uploads/poetry_images

# 保留最近90天的备份
find /backups -name "images_*.tar.gz" -mtime +90 -delete
```

### 9.3 升级策略

**滚动升级步骤**:
1. 备份数据库和文件
2. 在测试环境验证新版本
3. 停止部分Worker
4. 更新代码和依赖
5. 执行数据库迁移
6. 重启服务
7. 验证功能正常
8. 逐步升级其他Worker

**回滚计划**:
1. 保留上一版本的代码
2. 保留数据库备份
3. 准备回滚脚本
4. 测试回滚流程

---

## 10. 联系支持

如遇到无法解决的问题，请联系技术支持：

- **技术支持邮箱**: support@example.com
- **紧急联系电话**: +86-xxx-xxxx-xxxx
- **工单系统**: https://support.example.com
- **开发者社区**: https://community.example.com

提供以下信息以便快速定位问题：
1. 错误日志
2. 系统配置信息
3. 复现步骤
4. 环境信息（操作系统、Python版本等）

---

**文档版本**: v1.0.0  
**最后更新**: 2024-01-15  
**维护者**: 运维团队
