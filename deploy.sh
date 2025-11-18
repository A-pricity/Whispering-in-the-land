#!/bin/bash

# ============================================
# 自动化部署脚本 - Linux/Mac
# ============================================

set -e  # 遇到错误立即退出

# 颜色输出
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# 日志函数
log_info() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

log_warn() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# 检查必要的命令
check_requirements() {
    log_info "检查系统依赖..."
    
    if ! command -v docker &> /dev/null; then
        log_error "Docker未安装，请先安装Docker"
        exit 1
    fi
    
    if ! command -v docker-compose &> /dev/null; then
        log_error "Docker Compose未安装，请先安装Docker Compose"
        exit 1
    fi
    
    log_info "系统依赖检查通过"
}

# 检查环境变量文件
check_env_file() {
    log_info "检查环境变量配置..."
    
    if [ ! -f .env ]; then
        log_error ".env文件不存在"
        log_info "请复制.env.example为.env并填写配置"
        log_info "命令: cp .env.example .env"
        exit 1
    fi
    
    # 检查关键配置项
    source .env
    
    if [ "$DB_PASSWORD" = "your_secure_password_here_change_in_production" ]; then
        log_error "请修改.env文件中的DB_PASSWORD"
        exit 1
    fi
    
    if [ "$JWT_SECRET" = "your_jwt_secret_key_change_in_production_min_32_chars" ]; then
        log_error "请修改.env文件中的JWT_SECRET"
        exit 1
    fi
    
    if [ "$ENCRYPTION_KEY" = "your_encryption_key_change_in_production" ]; then
        log_error "请修改.env文件中的ENCRYPTION_KEY"
        exit 1
    fi
    
    log_info "环境变量配置检查通过"
}

# 创建必要的目录
create_directories() {
    log_info "创建必要的目录..."
    
    mkdir -p backups/postgres
    mkdir -p backups/uploads
    mkdir -p logs
    
    log_info "目录创建完成"
}

# 备份数据
backup_data() {
    log_info "备份现有数据..."
    
    if docker ps -a | grep -q poetry_postgres; then
        BACKUP_FILE="backups/postgres/backup_$(date +%Y%m%d_%H%M%S).sql"
        docker exec poetry_postgres pg_dump -U postgres poetry_platform > "$BACKUP_FILE"
        log_info "数据库备份完成: $BACKUP_FILE"
    else
        log_warn "未找到运行中的数据库容器，跳过备份"
    fi
}

# 停止现有服务
stop_services() {
    log_info "停止现有服务..."
    
    if docker-compose ps | grep -q "Up"; then
        docker-compose down
        log_info "服务已停止"
    else
        log_warn "没有运行中的服务"
    fi
}

# 拉取最新代码
pull_code() {
    log_info "拉取最新代码..."
    
    if [ -d .git ]; then
        git pull origin main
        log_info "代码更新完成"
    else
        log_warn "不是Git仓库，跳过代码拉取"
    fi
}

# 构建镜像
build_images() {
    log_info "构建Docker镜像..."
    
    export BUILD_DATE=$(date -u +'%Y-%m-%dT%H:%M:%SZ')
    docker-compose build --no-cache
    
    log_info "镜像构建完成"
}

# 启动服务
start_services() {
    log_info "启动服务..."
    
    docker-compose up -d
    
    log_info "等待服务启动..."
    sleep 10
    
    # 检查服务状态
    if docker-compose ps | grep -q "Up"; then
        log_info "服务启动成功"
    else
        log_error "服务启动失败"
        docker-compose logs --tail=50
        exit 1
    fi
}

# 运行数据库迁移
run_migrations() {
    log_info "运行数据库迁移..."
    
    docker-compose exec -T backend alembic upgrade head
    
    log_info "数据库迁移完成"
}

# 初始化数据
init_data() {
    log_info "初始化基础数据..."
    
    docker-compose exec -T backend python init_basic_data.py
    docker-compose exec -T backend python init_achievements.py
    
    log_info "基础数据初始化完成"
}

# 健康检查
health_check() {
    log_info "执行健康检查..."
    
    # 检查后端服务
    if curl -f http://localhost:8000/health > /dev/null 2>&1; then
        log_info "后端服务健康检查通过"
    else
        log_error "后端服务健康检查失败"
        exit 1
    fi
    
    # 检查前端服务
    if curl -f http://localhost:80/health > /dev/null 2>&1; then
        log_info "前端服务健康检查通过"
    else
        log_warn "前端服务健康检查失败（可能未部署前端）"
    fi
    
    log_info "健康检查完成"
}

# 显示服务状态
show_status() {
    log_info "服务状态:"
    docker-compose ps
    
    echo ""
    log_info "访问地址:"
    echo "  前端: http://localhost:80"
    echo "  后端API: http://localhost:8000"
    echo "  API文档: http://localhost:8000/docs"
    echo "  Flower监控: http://localhost:5555"
    
    echo ""
    log_info "查看日志命令:"
    echo "  所有服务: docker-compose logs -f"
    echo "  后端服务: docker-compose logs -f backend"
    echo "  Celery Worker: docker-compose logs -f celery_worker"
}

# 清理旧镜像
cleanup() {
    log_info "清理未使用的Docker资源..."
    
    docker system prune -f
    
    log_info "清理完成"
}

# 主函数
main() {
    echo "============================================"
    echo "  诗词里的山河 - 自动化部署脚本"
    echo "============================================"
    echo ""
    
    # 解析命令行参数
    SKIP_BACKUP=false
    SKIP_MIGRATION=false
    SKIP_INIT=false
    
    while [[ $# -gt 0 ]]; do
        case $1 in
            --skip-backup)
                SKIP_BACKUP=true
                shift
                ;;
            --skip-migration)
                SKIP_MIGRATION=true
                shift
                ;;
            --skip-init)
                SKIP_INIT=true
                shift
                ;;
            --help)
                echo "用法: ./deploy.sh [选项]"
                echo ""
                echo "选项:"
                echo "  --skip-backup      跳过数据备份"
                echo "  --skip-migration   跳过数据库迁移"
                echo "  --skip-init        跳过数据初始化"
                echo "  --help             显示帮助信息"
                exit 0
                ;;
            *)
                log_error "未知选项: $1"
                echo "使用 --help 查看帮助"
                exit 1
                ;;
        esac
    done
    
    # 执行部署步骤
    check_requirements
    check_env_file
    create_directories
    
    if [ "$SKIP_BACKUP" = false ]; then
        backup_data
    fi
    
    stop_services
    pull_code
    build_images
    start_services
    
    if [ "$SKIP_MIGRATION" = false ]; then
        run_migrations
    fi
    
    if [ "$SKIP_INIT" = false ]; then
        init_data
    fi
    
    health_check
    cleanup
    show_status
    
    echo ""
    log_info "部署完成！"
}

# 执行主函数
main "$@"
