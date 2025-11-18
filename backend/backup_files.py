"""
文件备份脚本
支持定时备份uploads目录
"""
import os
import shutil
import datetime
import logging
import argparse
import tarfile
from pathlib import Path
from config import settings

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class FileBackup:
    """文件备份管理器"""
    
    def __init__(self, source_dir: str = None, backup_dir: str = "backups/files"):
        self.source_dir = Path(source_dir or settings.UPLOAD_DIR)
        self.backup_dir = Path(backup_dir)
        self.backup_dir.mkdir(parents=True, exist_ok=True)
        
        if not self.source_dir.exists():
            logger.warning(f"Source directory does not exist: {self.source_dir}")
    
    def create_backup(self, keep_days: int = 30) -> str:
        """
        创建文件备份
        
        Args:
            keep_days: 保留备份的天数
            
        Returns:
            备份文件路径
        """
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_file = self.backup_dir / f"files_backup_{timestamp}.tar.gz"
        
        logger.info(f"Starting file backup from {self.source_dir} to {backup_file}")
        
        try:
            # 统计文件数量和大小
            file_count = 0
            total_size = 0
            
            for root, dirs, files in os.walk(self.source_dir):
                file_count += len(files)
                for file in files:
                    file_path = Path(root) / file
                    if file_path.exists():
                        total_size += file_path.stat().st_size
            
            logger.info(f"Found {file_count} files, total size: {total_size / 1024 / 1024:.2f}MB")
            
            # 创建tar.gz压缩包
            with tarfile.open(backup_file, "w:gz") as tar:
                tar.add(
                    self.source_dir,
                    arcname=self.source_dir.name,
                    recursive=True
                )
            
            # 记录备份文件大小
            backup_size = backup_file.stat().st_size
            compression_ratio = (1 - backup_size / total_size) * 100 if total_size > 0 else 0
            
            logger.info(
                f"Backup completed: {backup_size / 1024 / 1024:.2f}MB "
                f"(compression: {compression_ratio:.1f}%)"
            )
            
            # 清理旧备份
            self.cleanup_old_backups(keep_days)
            
            return str(backup_file)
            
        except Exception as e:
            logger.error(f"Backup failed: {e}")
            raise
    
    def create_incremental_backup(self, keep_days: int = 30) -> str:
        """
        创建增量备份（仅备份修改过的文件）
        
        Args:
            keep_days: 保留备份的天数
            
        Returns:
            备份文件路径
        """
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_file = self.backup_dir / f"files_incremental_{timestamp}.tar.gz"
        
        logger.info(f"Starting incremental backup from {self.source_dir}")
        
        try:
            # 查找最近的备份时间
            last_backup_time = self.get_last_backup_time()
            
            if last_backup_time:
                logger.info(f"Last backup: {last_backup_time}")
            else:
                logger.info("No previous backup found, creating full backup")
                return self.create_backup(keep_days)
            
            # 收集修改过的文件
            modified_files = []
            file_count = 0
            total_size = 0
            
            for root, dirs, files in os.walk(self.source_dir):
                for file in files:
                    file_path = Path(root) / file
                    if file_path.exists():
                        mtime = datetime.datetime.fromtimestamp(file_path.stat().st_mtime)
                        if mtime > last_backup_time:
                            modified_files.append(file_path)
                            file_count += 1
                            total_size += file_path.stat().st_size
            
            if not modified_files:
                logger.info("No modified files found, skipping backup")
                return None
            
            logger.info(
                f"Found {file_count} modified files, "
                f"total size: {total_size / 1024 / 1024:.2f}MB"
            )
            
            # 创建增量备份
            with tarfile.open(backup_file, "w:gz") as tar:
                for file_path in modified_files:
                    arcname = file_path.relative_to(self.source_dir.parent)
                    tar.add(file_path, arcname=arcname)
            
            backup_size = backup_file.stat().st_size
            logger.info(f"Incremental backup completed: {backup_size / 1024 / 1024:.2f}MB")
            
            # 清理旧备份
            self.cleanup_old_backups(keep_days)
            
            return str(backup_file)
            
        except Exception as e:
            logger.error(f"Incremental backup failed: {e}")
            raise
    
    def get_last_backup_time(self) -> datetime.datetime:
        """获取最近一次备份的时间"""
        backups = list(self.backup_dir.glob("files_backup_*.tar.gz"))
        backups.extend(self.backup_dir.glob("files_incremental_*.tar.gz"))
        
        if not backups:
            return None
        
        # 找到最新的备份文件
        latest_backup = max(backups, key=lambda p: p.stat().st_mtime)
        return datetime.datetime.fromtimestamp(latest_backup.stat().st_mtime)
    
    def cleanup_old_backups(self, keep_days: int):
        """清理旧备份文件"""
        cutoff_date = datetime.datetime.now() - datetime.timedelta(days=keep_days)
        
        logger.info(f"Cleaning up backups older than {keep_days} days")
        
        deleted_count = 0
        deleted_size = 0
        
        for pattern in ["files_backup_*.tar.gz", "files_incremental_*.tar.gz"]:
            for backup_file in self.backup_dir.glob(pattern):
                try:
                    # 从文件名提取时间戳
                    timestamp_str = backup_file.stem.replace("files_backup_", "").replace("files_incremental_", "").replace(".tar", "")
                    file_date = datetime.datetime.strptime(timestamp_str, "%Y%m%d_%H%M%S")
                    
                    if file_date < cutoff_date:
                        size = backup_file.stat().st_size
                        logger.info(f"Deleting old backup: {backup_file}")
                        backup_file.unlink()
                        deleted_count += 1
                        deleted_size += size
                except Exception as e:
                    logger.warning(f"Failed to process {backup_file}: {e}")
        
        logger.info(
            f"Deleted {deleted_count} old backup(s), "
            f"freed {deleted_size / 1024 / 1024:.2f}MB"
        )
    
    def restore_backup(self, backup_file: str, restore_dir: str = None):
        """
        恢复文件备份
        
        Args:
            backup_file: 备份文件路径
            restore_dir: 恢复目标目录（默认为原目录）
        """
        backup_path = Path(backup_file)
        
        if not backup_path.exists():
            raise FileNotFoundError(f"Backup file not found: {backup_file}")
        
        target_dir = Path(restore_dir) if restore_dir else self.source_dir.parent
        
        logger.warning(f"Starting file restore from {backup_file} to {target_dir}")
        logger.warning("This may overwrite existing files!")
        
        try:
            # 解压备份文件
            with tarfile.open(backup_path, "r:gz") as tar:
                # 安全检查：防止路径遍历攻击
                def is_safe_path(path: str) -> bool:
                    return not (path.startswith('/') or '..' in path)
                
                members = tar.getmembers()
                safe_members = [m for m in members if is_safe_path(m.name)]
                
                if len(safe_members) != len(members):
                    logger.warning(f"Skipped {len(members) - len(safe_members)} unsafe paths")
                
                tar.extractall(path=target_dir, members=safe_members)
            
            logger.info(f"Restore completed: {len(safe_members)} files restored")
            
        except Exception as e:
            logger.error(f"Restore failed: {e}")
            raise
    
    def list_backups(self):
        """列出所有备份文件"""
        backups = []
        
        for pattern in ["files_backup_*.tar.gz", "files_incremental_*.tar.gz"]:
            for backup_file in self.backup_dir.glob(pattern):
                size = backup_file.stat().st_size
                mtime = datetime.datetime.fromtimestamp(backup_file.stat().st_mtime)
                
                backup_type = "full" if "backup_" in backup_file.name else "incremental"
                
                backups.append({
                    "file": str(backup_file),
                    "type": backup_type,
                    "date": mtime.strftime("%Y-%m-%d %H:%M:%S"),
                    "size_mb": round(size / 1024 / 1024, 2)
                })
        
        # 按时间倒序排序
        backups.sort(key=lambda x: x['date'], reverse=True)
        
        return backups
    
    def verify_backup(self, backup_file: str) -> bool:
        """
        验证备份文件完整性
        
        Args:
            backup_file: 备份文件路径
            
        Returns:
            是否完整
        """
        backup_path = Path(backup_file)
        
        if not backup_path.exists():
            logger.error(f"Backup file not found: {backup_file}")
            return False
        
        try:
            logger.info(f"Verifying backup: {backup_file}")
            
            with tarfile.open(backup_path, "r:gz") as tar:
                # 尝试读取所有成员
                members = tar.getmembers()
                logger.info(f"Backup contains {len(members)} files")
                
                # 验证每个文件
                for member in members:
                    tar.extractfile(member)
            
            logger.info("Backup verification successful")
            return True
            
        except Exception as e:
            logger.error(f"Backup verification failed: {e}")
            return False


def main():
    """命令行入口"""
    parser = argparse.ArgumentParser(description="文件备份工具")
    parser.add_argument(
        'action',
        choices=['backup', 'incremental', 'restore', 'list', 'verify'],
        help='操作类型'
    )
    parser.add_argument(
        '--source',
        help='源目录（默认为uploads）'
    )
    parser.add_argument(
        '--file',
        help='恢复或验证时指定备份文件路径'
    )
    parser.add_argument(
        '--restore-dir',
        help='恢复目标目录'
    )
    parser.add_argument(
        '--keep-days',
        type=int,
        default=30,
        help='保留备份的天数（默认30天）'
    )
    parser.add_argument(
        '--backup-dir',
        default='backups/files',
        help='备份目录（默认backups/files）'
    )
    
    args = parser.parse_args()
    
    backup_manager = FileBackup(
        source_dir=args.source,
        backup_dir=args.backup_dir
    )
    
    if args.action == 'backup':
        backup_file = backup_manager.create_backup(keep_days=args.keep_days)
        print(f"Backup created: {backup_file}")
    
    elif args.action == 'incremental':
        backup_file = backup_manager.create_incremental_backup(keep_days=args.keep_days)
        if backup_file:
            print(f"Incremental backup created: {backup_file}")
        else:
            print("No changes detected, backup skipped")
    
    elif args.action == 'restore':
        if not args.file:
            print("Error: --file is required for restore action")
            return 1
        backup_manager.restore_backup(args.file, restore_dir=args.restore_dir)
        print("Restore completed")
    
    elif args.action == 'list':
        backups = backup_manager.list_backups()
        if not backups:
            print("No backups found")
        else:
            print(f"Found {len(backups)} backup(s):")
            for backup in backups:
                print(
                    f"  [{backup['type']:12}] {backup['date']} - "
                    f"{backup['size_mb']}MB - {backup['file']}"
                )
    
    elif args.action == 'verify':
        if not args.file:
            print("Error: --file is required for verify action")
            return 1
        is_valid = backup_manager.verify_backup(args.file)
        if is_valid:
            print("Backup is valid")
        else:
            print("Backup is corrupted")
            return 1
    
    return 0


if __name__ == "__main__":
    exit(main())
