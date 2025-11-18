#!/bin/bash
# 监控系统快速设置脚本

echo "=========================================="
echo "诗词平台监控系统设置"
echo "=========================================="
echo ""

# 创建必要的目录
echo "1. 创建备份目录..."
mkdir -p backups/database
mkdir -p backups/files
mkdir -p logs
echo "✓ 目录创建完成"
echo ""

# 检查PostgreSQL客户端工具
echo "2. 检查PostgreSQL客户端工具..."
if command -v pg_dump &> /dev/null; then
    echo "✓ pg_dump 已安装: $(pg_dump --version)"
else
    echo "✗ pg_dump 未安装"
    echo "  请安装PostgreSQL客户端工具："
    echo "  - Ubuntu/Debian: sudo apt-get install postgresql-client"
    echo "  - CentOS/RHEL: sudo yum install postgresql"
    echo "  - macOS: brew install postgresql"
fi
echo ""

# 检查Python依赖
echo "3. 检查Python依赖..."
if python -c "import prometheus_client" 2>/dev/null; then
    echo "✓ prometheus-client 已安装"
else
    echo "✗ prometheus-client 未安装"
    echo "  运行: pip install prometheus-client"
fi
echo ""

# 测试数据库连接
echo "4. 测试数据库连接..."
if python -c "from database import engine; engine.connect()" 2>/dev/null; then
    echo "✓ 数据库连接成功"
else
    echo "✗ 数据库连接失败"
    echo "  请检查 .env 文件中的 DATABASE_URL 配置"
fi
echo ""

# 测试Redis连接
echo "5. 测试Redis连接..."
if python -c "from redis_client import test_redis_connection; test_redis_connection()" 2>/dev/null; then
    echo "✓ Redis连接成功"
else
    echo "✗ Redis连接失败"
    echo "  请检查 .env 文件中的 REDIS_URL 配置"
fi
echo ""

# 创建测试备份
echo "6. 创建测试备份..."
read -p "是否创建测试备份？(y/n) " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    echo "  创建数据库备份..."
    if python backup_database.py backup --keep-days 7; then
        echo "  ✓ 数据库备份成功"
    else
        echo "  ✗ 数据库备份失败"
    fi
    
    echo "  创建文件备份..."
    if python backup_files.py backup --keep-days 30; then
        echo "  ✓ 文件备份成功"
    else
        echo "  ✗ 文件备份失败"
    fi
fi
echo ""

# 设置定时任务
echo "7. 设置定时任务..."
echo "要设置自动备份，请执行以下命令："
echo ""
echo "  crontab -e"
echo ""
echo "然后添加以下行："
echo ""
echo "  # 每天凌晨2点执行备份"
echo "  0 2 * * * $(pwd)/cron_backup.sh"
echo ""
read -p "是否现在打开crontab编辑器？(y/n) " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    crontab -e
fi
echo ""

# 显示监控端点
echo "=========================================="
echo "监控端点："
echo "=========================================="
echo ""
echo "基础健康检查:"
echo "  http://localhost:8000/health"
echo ""
echo "详细健康检查:"
echo "  http://localhost:8000/api/v1/monitoring/health/detailed"
echo ""
echo "Prometheus指标:"
echo "  http://localhost:8000/metrics"
echo ""
echo "AI服务监控:"
echo "  http://localhost:8000/api/v1/monitoring/ai-services"
echo ""
echo "系统统计:"
echo "  http://localhost:8000/api/v1/monitoring/stats"
echo ""
echo "=========================================="
echo "设置完成！"
echo "=========================================="
echo ""
echo "查看完整文档: MONITORING_AND_BACKUP_GUIDE.md"
