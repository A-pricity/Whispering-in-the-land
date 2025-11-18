#!/bin/bash

# ============================================
# 服务监控脚本
# ============================================

# 颜色输出
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

log_info() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

log_warn() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# 检查服务健康状态
check_service() {
    local service_name=$1
    local url=$2
    
    if curl -f -s "$url" > /dev/null 2>&1; then
        log_info "$service_name: ✓ 正常"
        return 0
    else
        log_error "$service_name: ✗ 异常"
        return 1
    fi
}

# 检查容器状态
check_container() {
    local container_name=$1
    
    if docker ps | grep -q "$container_name"; then
        local status=$(docker inspect --format='{{.State.Status}}' "$container_name")
        if [ "$status" = "running" ]; then
            log_info "$container_name: ✓ 运行中"
            return 0
        else
            log_error "$container_name: ✗ 状态异常 ($status)"
            return 1
        fi
    else
        log_error "$container_name: ✗ 未运行"
        return 1
    fi
}

# 检查磁盘空间
check_disk_space() {
    log_info "检查磁盘空间..."
    
    local usage=$(df -h / | awk 'NR==2 {print $5}' | sed 's/%//')
    
    if [ "$usage" -lt 80 ]; then
        log_info "磁盘使用率: ${usage}% ✓"
    elif [ "$usage" -lt 90 ]; then
        log_warn "磁盘使用率: ${usage}% ⚠"
    else
        log_error "磁盘使用率: ${usage}% ✗ 空间不足"
    fi
}

# 检查内存使用
check_memory() {
    log_info "检查内存使用..."
    
    local total=$(free -m | awk 'NR==2 {print $2}')
    local used=$(free -m | awk 'NR==2 {print $3}')
    local usage=$((used * 100 / total))
    
    if [ "$usage" -lt 80 ]; then
        log_info "内存使用率: ${usage}% ✓"
    elif [ "$usage" -lt 90 ]; then
        log_warn "内存使用率: ${usage}% ⚠"
    else
        log_error "内存使用率: ${usage}% ✗ 内存不足"
    fi
}

# 检查数据库连接
check_database() {
    log_info "检查数据库连接..."
    
    if docker exec poetry_postgres pg_isready -U postgres > /dev/null 2>&1; then
        log_info "数据库连接: ✓ 正常"
        
        # 检查数据库大小
        local db_size=$(docker exec poetry_postgres psql -U postgres -d poetry_platform -t -c "SELECT pg_size_pretty(pg_database_size('poetry_platform'));" | xargs)
        log_info "数据库大小: $db_size"
    else
        log_error "数据库连接: ✗ 异常"
    fi
}

# 检查Redis连接
check_redis() {
    log_info "检查Redis连接..."
    
    if docker exec poetry_redis redis-cli ping > /dev/null 2>&1; then
        log_info "Redis连接: ✓ 正常"
        
        # 检查Redis内存使用
        local redis_memory=$(docker exec poetry_redis redis-cli info memory | grep used_memory_human | cut -d: -f2 | tr -d '\r')
        log_info "Redis内存使用: $redis_memory"
    else
        log_error "Redis连接: ✗ 异常"
    fi
}

# 检查Celery队列
check_celery() {
    log_info "检查Celery队列..."
    
    local active_tasks=$(docker exec poetry_celery_worker celery -A tasks.celery_app inspect active 2>/dev/null | grep -c "task")
    log_info "活跃任务数: $active_tasks"
}

# 主函数
main() {
    echo "============================================"
    echo "  服务监控报告"
    echo "  时间: $(date '+%Y-%m-%d %H:%M:%S')"
    echo "============================================"
    echo ""
    
    # 检查容器状态
    log_info "=== 容器状态 ==="
    check_container "poetry_postgres"
    check_container "poetry_redis"
    check_container "poetry_backend"
    check_container "poetry_celery_worker"
    check_container "poetry_celery_beat"
    check_container "poetry_frontend"
    echo ""
    
    # 检查服务健康
    log_info "=== 服务健康检查 ==="
    check_service "后端API" "http://localhost:8000/health"
    check_service "前端应用" "http://localhost:80/health"
    echo ""
    
    # 检查数据库和Redis
    log_info "=== 数据存储 ==="
    check_database
    check_redis
    echo ""
    
    # 检查Celery
    log_info "=== 异步任务 ==="
    check_celery
    echo ""
    
    # 检查系统资源
    log_info "=== 系统资源 ==="
    check_disk_space
    check_memory
    echo ""
    
    # 显示Docker资源使用
    log_info "=== Docker资源使用 ==="
    docker stats --no-stream --format "table {{.Container}}\t{{.CPUPerc}}\t{{.MemUsage}}"
    echo ""
    
    log_info "监控完成"
}

# 执行主函数
main "$@"
