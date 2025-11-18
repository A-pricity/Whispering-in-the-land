"""
初始化基础数据脚本

运行此脚本以初始化学段和教材版本等基础数据
"""
import sys
from sqlalchemy.orm import Session

from database import SessionLocal, engine
from models import Base, GradeLevelData, TextbookVersion
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def init_grade_levels(db: Session):
    """初始化学段数据"""
    grade_levels = [
        {
            "name": "primary",
            "display_name": "小学",
            "order": 1
        },
        {
            "name": "middle",
            "display_name": "初中",
            "order": 2
        },
        {
            "name": "high",
            "display_name": "高中",
            "order": 3
        }
    ]
    
    for grade_data in grade_levels:
        # 检查是否已存在
        existing = db.query(GradeLevelData).filter(
            GradeLevelData.name == grade_data["name"]
        ).first()
        
        if not existing:
            grade_level = GradeLevelData(**grade_data)
            db.add(grade_level)
            logger.info(f"Created grade level: {grade_data['display_name']}")
        else:
            logger.info(f"Grade level already exists: {grade_data['display_name']}")
    
    db.commit()


def init_textbook_versions(db: Session):
    """初始化教材版本数据"""
    textbook_versions = [
        {
            "name": "renjiao",
            "display_name": "人教版",
            "publisher": "人民教育出版社"
        },
        {
            "name": "beishida",
            "display_name": "北师大版",
            "publisher": "北京师范大学出版社"
        },
        {
            "name": "sujiao",
            "display_name": "苏教版",
            "publisher": "江苏教育出版社"
        },
        {
            "name": "yuwen",
            "display_name": "语文版",
            "publisher": "语文出版社"
        },
        {
            "name": "hunan",
            "display_name": "湘教版",
            "publisher": "湖南教育出版社"
        },
        {
            "name": "shanghai",
            "display_name": "沪教版",
            "publisher": "上海教育出版社"
        }
    ]
    
    for textbook_data in textbook_versions:
        # 检查是否已存在
        existing = db.query(TextbookVersion).filter(
            TextbookVersion.name == textbook_data["name"]
        ).first()
        
        if not existing:
            textbook_version = TextbookVersion(**textbook_data)
            db.add(textbook_version)
            logger.info(f"Created textbook version: {textbook_data['display_name']}")
        else:
            logger.info(f"Textbook version already exists: {textbook_data['display_name']}")
    
    db.commit()


def main():
    """主函数"""
    logger.info("Starting basic data initialization...")
    
    # 创建数据库表（如果不存在）
    Base.metadata.create_all(bind=engine)
    
    # 创建数据库会话
    db = SessionLocal()
    
    try:
        # 初始化学段数据
        logger.info("Initializing grade levels...")
        init_grade_levels(db)
        
        # 初始化教材版本数据
        logger.info("Initializing textbook versions...")
        init_textbook_versions(db)
        
        logger.info("Basic data initialization completed successfully!")
        
    except Exception as e:
        logger.error(f"Error during initialization: {e}")
        db.rollback()
        sys.exit(1)
    finally:
        db.close()


if __name__ == "__main__":
    main()
