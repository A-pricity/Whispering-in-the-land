#!/bin/bash

# ============================================
# 数据备份脚本
# ============================================

set -e

# 配置
BACKUP_DIR="./backups"
POSTGRES_BACKUP_DIR="$BACKUP_DIR/postgres"
UPLOADS_BACKUP_DIR="$BACKUP_DIR/uploads"
RETENTION_DAYS=${BACKUP_RETENTION_DAYS:-7}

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

# 创建备份目录
create_backup_dirs() {
    mkdir -p "$POSTGRES_BACKUP_DIR"
    mkdir -p "$UPLOADS_BACKUP_DIR"
}

# 备份PostgreSQL数据库
backup_postgres() {
    log_info "开始备份PostgreSQL数据库..."
    
    TIMESTAMP=$(date +%Y%m%d_%H%M%S)
    BACKUP_FILE="$POSTGRES_BACKUP_DIR/backup_$TIMESTAMP.sql"
    
    # 检查容器是否运行
    if ! docker ps | grep -q poetry_postgres; then
        log_error "PostgreSQL容器未运行"
        return 1
    fi
    
    # 执行备份
    docker exec poetry_postgres pg_dump -U postgres poetry_platform > "$BACKUP_FILE"
    
    # 压缩备份文件
    gzip "$BACKUP_FILE"
    
    log_info "数据库备份完成: ${BACKUP_FILE}.gz"
    
    # 显示备份文件大小
    SIZE=$(du -h "${BACKUP_FILE}.gz" | cut -f1)
    log_info "备份文件大小: $SIZE"
}

# 备份上传文件
backup_uploads() {
    log_info "开始备份上传文件..."
    
    TIMESTAMP=$(date +%Y%m%d_%H%M%S)
    BACKUP_FILE="$UPLOADS_BACKUP_DIR/uploads_$TIMESTAMP.tar.gz"
    
    # 检查uploads目录是否存在
    if [ ! -d "./backend/uploads" ]; then
        log_warn "uploads目录不存在，跳过备份"
        return 0
    fi
    
    # 打包上传文件
    tar -czf "$BACKUP_FILE" -C ./backend uploads/
    
    log_info "上传文件备份完成: $BACKUP_FILE"
    
    # 显示备份文件大小
    SIZE=$(du -h "$BACKUP_FILE" | cut -f1)
    log_info "备份文件大小: $SIZE"
}

# 清理旧备份
cleanup_old_backups() {
    log_info "清理${RETENTION_DAYS}天前的旧备份..."
    
    # 清理PostgreSQL备份
    find "$POSTGRES_BACKUP_DIR" -name "backup_*.sql.gz" -mtime +$RETENTION_DAYS -delete
    
    # 清理上传文件备份
    find "$UPLOADS_BACKUP_DIR" -name "uploads_*.tar.gz" -mtime +$RETENTION_DAYS -delete
    
    log_info "旧备份清理完成"
}

# 显示备份统计
show_backup_stats() {
    log_info "备份统计信息:"
    
    echo "PostgreSQL备份:"
    ls -lh "$POSTGRES_BACKUP_DIR" | tail -n +2
    
    echo ""
    echo "上传文件备份:"
    ls -lh "$UPLOADS_BACKUP_DIR" | tail -n +2
    
    echo ""
    TOTAL_SIZE=$(du -sh "$BACKUP_DIR" | cut -f1)
    log_info "备份总大小: $TOTAL_SIZE"
}

# 主函数
main() {
    echo "============================================"
    echo "  数据备份脚本"
    echo "============================================"
    echo ""
    
    create_backup_dirs
    backup_postgres
    backup_uploads
    cleanup_old_backups
    show_backup_stats
    
    echo ""
    log_info "备份完成！"
}

# 执行主函数
main "$@"
