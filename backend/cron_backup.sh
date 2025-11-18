#!/bin/bash
# 定时备份脚本
# 用于cron定时任务，自动备份数据库和文件

# 设置脚本目录
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

# 日志文件
LOG_FILE="logs/backup.log"
mkdir -p logs

# 记录日志函数
log() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] $1" | tee -a "$LOG_FILE"
}

log "========== Starting scheduled backup =========="

# 激活虚拟环境（如果存在）
if [ -d "venv" ]; then
    source venv/bin/activate
    log "Virtual environment activated"
elif [ -d "../venv" ]; then
    source ../venv/bin/activate
    log "Virtual environment activated"
fi

# 备份数据库
log "Starting database backup..."
if python backup_database.py backup --keep-days 7; then
    log "Database backup completed successfully"
else
    log "ERROR: Database backup failed"
fi

# 备份文件（完整备份，每周一次）
DAY_OF_WEEK=$(date +%u)
if [ "$DAY_OF_WEEK" -eq 1 ]; then
    log "Starting full file backup (weekly)..."
    if python backup_files.py backup --keep-days 30; then
        log "Full file backup completed successfully"
    else
        log "ERROR: Full file backup failed"
    fi
else
    # 增量备份（每天）
    log "Starting incremental file backup..."
    if python backup_files.py incremental --keep-days 30; then
        log "Incremental file backup completed successfully"
    else
        log "ERROR: Incremental file backup failed"
    fi
fi

log "========== Backup completed =========="
log ""
