#!/bin/bash

# ============================================
# 数据恢复脚本
# ============================================

set -e

# 配置
BACKUP_DIR="./backups"
POSTGRES_BACKUP_DIR="$BACKUP_DIR/postgres"
UPLOADS_BACKUP_DIR="$BACKUP_DIR/uploads"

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

# 列出可用的备份
list_backups() {
    echo "可用的PostgreSQL备份:"
    ls -lh "$POSTGRES_BACKUP_DIR"/*.sql.gz 2>/dev/null | nl
    
    echo ""
    echo "可用的上传文件备份:"
    ls -lh "$UPLOADS_BACKUP_DIR"/*.tar.gz 2>/dev/null | nl
}

# 恢复PostgreSQL数据库
restore_postgres() {
    local backup_file=$1
    
    if [ -z "$backup_file" ]; then
        log_error "请指定备份文件"
        return 1
    fi
    
    if [ ! -f "$backup_file" ]; then
        log_error "备份文件不存在: $backup_file"
        return 1
    fi
    
    log_warn "警告: 此操作将覆盖现有数据库！"
    read -p "确认继续? (yes/no): " confirm
    
    if [ "$confirm" != "yes" ]; then
        log_info "操作已取消"
        return 0
    fi
    
    log_info "开始恢复PostgreSQL数据库..."
    
    # 检查容器是否运行
    if ! docker ps | grep -q poetry_postgres; then
        log_error "PostgreSQL容器未运行"
        return 1
    fi
    
    # 解压备份文件
    log_info "解压备份文件..."
    gunzip -c "$backup_file" > /tmp/restore.sql
    
    # 删除现有数据库
    log_info "删除现有数据库..."
    docker exec poetry_postgres psql -U postgres -c "DROP DATABASE IF EXISTS poetry_platform;"
    
    # 创建新数据库
    log_info "创建新数据库..."
    docker exec poetry_postgres psql -U postgres -c "CREATE DATABASE poetry_platform;"
    
    # 恢复数据
    log_info "恢复数据..."
    docker exec -i poetry_postgres psql -U postgres poetry_platform < /tmp/restore.sql
    
    # 清理临时文件
    rm /tmp/restore.sql
    
    log_info "数据库恢复完成"
}

# 恢复上传文件
restore_uploads() {
    local backup_file=$1
    
    if [ -z "$backup_file" ]; then
        log_error "请指定备份文件"
        return 1
    fi
    
    if [ ! -f "$backup_file" ]; then
        log_error "备份文件不存在: $backup_file"
        return 1
    fi
    
    log_warn "警告: 此操作将覆盖现有上传文件！"
    read -p "确认继续? (yes/no): " confirm
    
    if [ "$confirm" != "yes" ]; then
        log_info "操作已取消"
        return 0
    fi
    
    log_info "开始恢复上传文件..."
    
    # 备份现有文件
    if [ -d "./backend/uploads" ]; then
        log_info "备份现有上传文件..."
        mv ./backend/uploads ./backend/uploads.bak.$(date +%Y%m%d_%H%M%S)
    fi
    
    # 解压备份文件
    log_info "解压备份文件..."
    tar -xzf "$backup_file" -C ./backend/
    
    log_info "上传文件恢复完成"
}

# 主函数
main() {
    echo "============================================"
    echo "  数据恢复脚本"
    echo "============================================"
    echo ""
    
    if [ "$1" = "--list" ]; then
        list_backups
        exit 0
    fi
    
    if [ "$1" = "--postgres" ]; then
        if [ -z "$2" ]; then
            log_error "请指定备份文件"
            echo "用法: ./restore.sh --postgres <backup_file>"
            exit 1
        fi
        restore_postgres "$2"
        exit 0
    fi
    
    if [ "$1" = "--uploads" ]; then
        if [ -z "$2" ]; then
            log_error "请指定备份文件"
            echo "用法: ./restore.sh --uploads <backup_file>"
            exit 1
        fi
        restore_uploads "$2"
        exit 0
    fi
    
    # 显示帮助信息
    echo "用法:"
    echo "  ./restore.sh --list                    列出可用的备份"
    echo "  ./restore.sh --postgres <backup_file>  恢复PostgreSQL数据库"
    echo "  ./restore.sh --uploads <backup_file>   恢复上传文件"
    echo ""
    echo "示例:"
    echo "  ./restore.sh --list"
    echo "  ./restore.sh --postgres backups/postgres/backup_20240101_120000.sql.gz"
    echo "  ./restore.sh --uploads backups/uploads/uploads_20240101_120000.tar.gz"
}

# 执行主函数
main "$@"
