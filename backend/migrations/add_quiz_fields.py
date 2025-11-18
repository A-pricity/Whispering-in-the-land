"""
添加Quiz表的class_id, start_time, end_time字段

执行方式：
python migrations/add_quiz_fields.py
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import text
from database import engine
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def migrate():
    """执行数据库迁移"""
    try:
        with engine.connect() as conn:
            # 检查字段是否已存在
            result = conn.execute(text("""
                SELECT column_name 
                FROM information_schema.columns 
                WHERE table_name = 'quizzes' 
                AND column_name IN ('class_id', 'start_time', 'end_time')
            """))
            existing_columns = [row[0] for row in result]
            
            # 添加 class_id 字段
            if 'class_id' not in existing_columns:
                logger.info("添加 class_id 字段...")
                conn.execute(text("""
                    ALTER TABLE quizzes 
                    ADD COLUMN class_id UUID
                """))
                conn.execute(text("""
                    CREATE INDEX IF NOT EXISTS ix_quizzes_class_id 
                    ON quizzes(class_id)
                """))
                logger.info("✓ class_id 字段添加成功")
            else:
                logger.info("class_id 字段已存在，跳过")
            
            # 添加 start_time 字段
            if 'start_time' not in existing_columns:
                logger.info("添加 start_time 字段...")
                conn.execute(text("""
                    ALTER TABLE quizzes 
                    ADD COLUMN start_time TIMESTAMP WITH TIME ZONE
                """))
                logger.info("✓ start_time 字段添加成功")
            else:
                logger.info("start_time 字段已存在，跳过")
            
            # 添加 end_time 字段
            if 'end_time' not in existing_columns:
                logger.info("添加 end_time 字段...")
                conn.execute(text("""
                    ALTER TABLE quizzes 
                    ADD COLUMN end_time TIMESTAMP WITH TIME ZONE
                """))
                logger.info("✓ end_time 字段添加成功")
            else:
                logger.info("end_time 字段已存在，跳过")
            
            conn.commit()
            logger.info("\n数据库迁移完成！")
            
    except Exception as e:
        logger.error(f"数据库迁移失败: {e}")
        raise


def rollback():
    """回滚数据库迁移"""
    try:
        with engine.connect() as conn:
            logger.info("回滚数据库迁移...")
            
            # 删除索引
            conn.execute(text("""
                DROP INDEX IF EXISTS ix_quizzes_class_id
            """))
            
            # 删除字段
            conn.execute(text("""
                ALTER TABLE quizzes 
                DROP COLUMN IF EXISTS class_id,
                DROP COLUMN IF EXISTS start_time,
                DROP COLUMN IF EXISTS end_time
            """))
            
            conn.commit()
            logger.info("✓ 数据库迁移回滚成功")
            
    except Exception as e:
        logger.error(f"数据库迁移回滚失败: {e}")
        raise


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description='Quiz表字段迁移')
    parser.add_argument('--rollback', action='store_true', help='回滚迁移')
    args = parser.parse_args()
    
    if args.rollback:
        rollback()
    else:
        migrate()
