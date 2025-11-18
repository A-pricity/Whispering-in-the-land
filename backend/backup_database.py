"""
数据库备份脚本
支持定时备份PostgreSQL数据库
"""
import os
import subprocess
import datetime
import logging
import argparse
from pathlib import Path
from config import settings

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class DatabaseBackup:
    """数据库备份管理器"""
    
    def __init__(self, backup_dir: str = "backups/database"):
        self.backup_dir = Path(backup_dir)
        self.backup_dir.mkdir(parents=True, exist_ok=True)
        
        # 从DATABASE_URL解析连接信息
        self.parse_database_url()
    
    def parse_database_url(self):
        """解析数据库连接URL"""
        # postgresql://user:password@host:port/database
        url = settings.DATABASE_URL
        
        if not url.startswith("postgresql://"):
            raise ValueError("Invalid DATABASE_URL format")
        
        # 移除协议前缀
        url = url.replace("postgresql://", "")
        
        # 分离认证信息和主机信息
        if "@" in url:
            auth, host_db = url.split("@", 1)
            if ":" in auth:
                self.db_user, self.db_password = auth.split(":", 1)
            else:
                self.db_user = auth
                self.db_password = ""
        else:
            raise ValueError("DATABASE_URL must contain authentication info")
        
        # 分离主机和数据库
        if "/" in host_db:
            host_port, self.db_name = host_db.split("/", 1)
        else:
            raise ValueError("DATABASE_URL must contain database name")
        
        # 分离主机和端口
        if ":" in host_port:
            self.db_host, self.db_port = host_port.split(":", 1)
        else:
            self.db_host = host_port
            self.db_port = "5432"
    
    def create_backup(self, keep_days: int = 7) -> str:
        """
        创建数据库备份
        
        Args:
            keep_days: 保留备份的天数
            
        Returns:
            备份文件路径
        """
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_file = self.backup_dir / f"backup_{timestamp}.sql"
        
        logger.info(f"Starting database backup to {backup_file}")
        
        try:
            # 设置环境变量（用于pg_dump认证）
            env = os.environ.copy()
            env['PGPASSWORD'] = self.db_password
            
            # 构建pg_dump命令
            cmd = [
                'pg_dump',
                '-h', self.db_host,
                '-p', self.db_port,
                '-U', self.db_user,
                '-d', self.db_name,
                '-F', 'p',  # plain text format
                '-f', str(backup_file),
                '--no-owner',  # 不包含所有者信息
                '--no-acl',    # 不包含访问权限
            ]
            
            # 执行备份
            result = subprocess.run(
                cmd,
                env=env,
                capture_output=True,
                text=True,
                timeout=300  # 5分钟超时
            )
            
            if result.returncode != 0:
                logger.error(f"Backup failed: {result.stderr}")
                raise Exception(f"pg_dump failed: {result.stderr}")
            
            # 压缩备份文件
            compressed_file = self.compress_backup(backup_file)
            
            # 删除未压缩的文件
            backup_file.unlink()
            
            logger.info(f"Backup completed successfully: {compressed_file}")
            
            # 清理旧备份
            self.cleanup_old_backups(keep_days)
            
            return str(compressed_file)
            
        except subprocess.TimeoutExpired:
            logger.error("Backup timeout after 5 minutes")
            raise
        except Exception as e:
            logger.error(f"Backup failed: {e}")
            raise
    
    def compress_backup(self, backup_file: Path) -> Path:
        """压缩备份文件"""
        import gzip
        import shutil
        
        compressed_file = backup_file.with_suffix('.sql.gz')
        
        logger.info(f"Compressing backup to {compressed_file}")
        
        with open(backup_file, 'rb') as f_in:
            with gzip.open(compressed_file, 'wb') as f_out:
                shutil.copyfileobj(f_in, f_out)
        
        # 记录文件大小
        original_size = backup_file.stat().st_size
        compressed_size = compressed_file.stat().st_size
        ratio = (1 - compressed_size / original_size) * 100
        
        logger.info(
            f"Compression complete: {original_size / 1024 / 1024:.2f}MB -> "
            f"{compressed_size / 1024 / 1024:.2f}MB (saved {ratio:.1f}%)"
        )
        
        return compressed_file
    
    def cleanup_old_backups(self, keep_days: int):
        """清理旧备份文件"""
        cutoff_date = datetime.datetime.now() - datetime.timedelta(days=keep_days)
        
        logger.info(f"Cleaning up backups older than {keep_days} days")
        
        deleted_count = 0
        for backup_file in self.backup_dir.glob("backup_*.sql.gz"):
            # 从文件名提取时间戳
            try:
                timestamp_str = backup_file.stem.replace("backup_", "").replace(".sql", "")
                file_date = datetime.datetime.strptime(timestamp_str, "%Y%m%d_%H%M%S")
                
                if file_date < cutoff_date:
                    logger.info(f"Deleting old backup: {backup_file}")
                    backup_file.unlink()
                    deleted_count += 1
            except Exception as e:
                logger.warning(f"Failed to process {backup_file}: {e}")
        
        logger.info(f"Deleted {deleted_count} old backup(s)")
    
    def restore_backup(self, backup_file: str):
        """
        恢复数据库备份
        
        Args:
            backup_file: 备份文件路径
        """
        backup_path = Path(backup_file)
        
        if not backup_path.exists():
            raise FileNotFoundError(f"Backup file not found: {backup_file}")
        
        logger.warning(f"Starting database restore from {backup_file}")
        logger.warning("This will overwrite the current database!")
        
        try:
            # 如果是压缩文件，先解压
            if backup_path.suffix == '.gz':
                import gzip
                import tempfile
                
                with tempfile.NamedTemporaryFile(mode='wb', delete=False, suffix='.sql') as tmp_file:
                    with gzip.open(backup_path, 'rb') as f_in:
                        tmp_file.write(f_in.read())
                    sql_file = tmp_file.name
            else:
                sql_file = str(backup_path)
            
            # 设置环境变量
            env = os.environ.copy()
            env['PGPASSWORD'] = self.db_password
            
            # 构建psql命令
            cmd = [
                'psql',
                '-h', self.db_host,
                '-p', self.db_port,
                '-U', self.db_user,
                '-d', self.db_name,
                '-f', sql_file
            ]
            
            # 执行恢复
            result = subprocess.run(
                cmd,
                env=env,
                capture_output=True,
                text=True,
                timeout=600  # 10分钟超时
            )
            
            # 清理临时文件
            if backup_path.suffix == '.gz':
                os.unlink(sql_file)
            
            if result.returncode != 0:
                logger.error(f"Restore failed: {result.stderr}")
                raise Exception(f"psql failed: {result.stderr}")
            
            logger.info("Database restore completed successfully")
            
        except Exception as e:
            logger.error(f"Restore failed: {e}")
            raise
    
    def list_backups(self):
        """列出所有备份文件"""
        backups = []
        
        for backup_file in sorted(self.backup_dir.glob("backup_*.sql.gz"), reverse=True):
            size = backup_file.stat().st_size
            timestamp_str = backup_file.stem.replace("backup_", "").replace(".sql", "")
            
            try:
                file_date = datetime.datetime.strptime(timestamp_str, "%Y%m%d_%H%M%S")
                backups.append({
                    "file": str(backup_file),
                    "date": file_date.strftime("%Y-%m-%d %H:%M:%S"),
                    "size_mb": round(size / 1024 / 1024, 2)
                })
            except Exception as e:
                logger.warning(f"Failed to parse {backup_file}: {e}")
        
        return backups


def main():
    """命令行入口"""
    parser = argparse.ArgumentParser(description="数据库备份工具")
    parser.add_argument(
        'action',
        choices=['backup', 'restore', 'list'],
        help='操作类型'
    )
    parser.add_argument(
        '--file',
        help='恢复时指定备份文件路径'
    )
    parser.add_argument(
        '--keep-days',
        type=int,
        default=7,
        help='保留备份的天数（默认7天）'
    )
    parser.add_argument(
        '--backup-dir',
        default='backups/database',
        help='备份目录（默认backups/database）'
    )
    
    args = parser.parse_args()
    
    backup_manager = DatabaseBackup(backup_dir=args.backup_dir)
    
    if args.action == 'backup':
        backup_file = backup_manager.create_backup(keep_days=args.keep_days)
        print(f"Backup created: {backup_file}")
    
    elif args.action == 'restore':
        if not args.file:
            print("Error: --file is required for restore action")
            return 1
        backup_manager.restore_backup(args.file)
        print("Restore completed")
    
    elif args.action == 'list':
        backups = backup_manager.list_backups()
        if not backups:
            print("No backups found")
        else:
            print(f"Found {len(backups)} backup(s):")
            for backup in backups:
                print(f"  {backup['date']} - {backup['size_mb']}MB - {backup['file']}")
    
    return 0


if __name__ == "__main__":
    exit(main())
