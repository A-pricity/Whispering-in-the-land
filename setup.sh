#!/bin/bash

# 诗词里的山河古诗文AI教辅备课平台 - 初始化脚本

set -e

echo "=========================================="
echo "诗词里的山河古诗文AI教辅备课平台"
echo "项目初始化脚本"
echo "=========================================="
echo ""

# 检查Docker是否安装
if ! command -v docker &> /dev/null; then
    echo "错误: Docker未安装，请先安装Docker"
    exit 1
fi

# 检查Docker Compose是否安装
if ! command -v docker-compose &> /dev/null; then
    echo "错误: Docker Compose未安装，请先安装Docker Compose"
    exit 1
fi

# 创建.env文件
if [ ! -f .env ]; then
    echo "创建.env文件..."
    cp .env.example .env
    
    # 生成随机密钥
    JWT_SECRET=$(openssl rand -hex 32)
    ENCRYPTION_KEY=$(python3 -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())" 2>/dev/null || echo "your-encryption-key-change-in-production")
    DB_PASSWORD=$(openssl rand -hex 16)
    
    # 替换密钥
    sed -i.bak "s/your_secure_password_here/$DB_PASSWORD/g" .env
    sed -i.bak "s/your_jwt_secret_key_change_in_production/$JWT_SECRET/g" .env
    sed -i.bak "s/your_encryption_key_change_in_production/$ENCRYPTION_KEY/g" .env
    rm .env.bak
    
    echo "✓ .env文件已创建并配置随机密钥"
else
    echo "✓ .env文件已存在"
fi

# 创建必要的目录
echo "创建必要的目录..."
mkdir -p backend/uploads/syllabi
mkdir -p backend/uploads/avatars
mkdir -p backend/logs
echo "✓ 目录创建完成"

# 启动Docker服务
echo ""
echo "启动Docker服务..."
docker-compose up -d postgres redis

# 等待数据库启动
echo "等待PostgreSQL启动..."
sleep 10

# 检查数据库是否就绪
until docker-compose exec -T postgres pg_isready -U postgres > /dev/null 2>&1; do
    echo "等待PostgreSQL就绪..."
    sleep 2
done
echo "✓ PostgreSQL已就绪"

# 检查Redis是否就绪
echo "检查Redis连接..."
until docker-compose exec -T redis redis-cli ping > /dev/null 2>&1; do
    echo "等待Redis就绪..."
    sleep 2
done
echo "✓ Redis已就绪"

# 构建并启动后端服务
echo ""
echo "构建并启动后端服务..."
docker-compose up -d --build backend

# 等待后端服务启动
echo "等待后端服务启动..."
sleep 5

# 运行数据库迁移
echo ""
echo "运行数据库迁移..."
docker-compose exec -T backend alembic upgrade head
echo "✓ 数据库迁移完成"

# 启动Celery服务
echo ""
echo "启动Celery服务..."
docker-compose up -d celery_worker celery_beat
echo "✓ Celery服务已启动"

# 显示服务状态
echo ""
echo "=========================================="
echo "服务状态:"
echo "=========================================="
docker-compose ps

echo ""
echo "=========================================="
echo "初始化完成！"
echo "=========================================="
echo ""
echo "访问地址:"
echo "  - API文档: http://localhost:8000/docs"
echo "  - 健康检查: http://localhost:8000/health"
echo ""
echo "常用命令:"
echo "  - 查看日志: docker-compose logs -f backend"
echo "  - 停止服务: docker-compose down"
echo "  - 重启服务: docker-compose restart"
echo ""
