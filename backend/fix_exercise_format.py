"""
修复练习题格式问题的脚本
"""
import sys
import json
import re
from sqlalchemy.orm import Session
from database import SessionLocal
from models import Exercise, QuestionType
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def fix_question_text(question_text: str, options: dict = None) -> str:
    """
    修复题目文本，移除可能混入的选项内容
    
    Args:
        question_text: 原始题目文本
        options: 选项字典
        
    Returns:
        清理后的题目文本
    """
    if not question_text:
        return question_text
    
    # 移除题目中重复的诗词标题
    question_text = re.sub(r'《(.+?)》《\1》', r'《\1》', question_text)
    
    # 如果题目中包含选项内容（以.A. .B. .C. .D.分隔），移除它们
    if options and '.A.' in question_text:
        # 找到第一个选项标记的位置
        match = re.search(r'\.[A-D]\.', question_text)
        if match:
            # 只保留选项标记之前的内容
            question_text = question_text[:match.start()].strip()
    
    # 移除末尾的问号后的多余内容
    if '？' in question_text:
        parts = question_text.split('？')
        if len(parts) > 1:
            # 保留第一个问号及其之前的内容
            question_text = parts[0] + '？'
    
    return question_text.strip()


def fix_options(options: dict) -> dict:
    """
    修复选项格式
    
    Args:
        options: 原始选项字典
        
    Returns:
        修复后的选项字典
    """
    if not options or not isinstance(options, dict):
        return options
    
    fixed_options = {}
    
    for key, value in options.items():
        # 确保key是大写字母
        key = key.upper()
        
        # 移除选项值开头的标记（如"A. "）
        value = re.sub(r'^[A-D]\.?\s*', '', str(value))
        
        # 移除选项值中的多余空格
        value = ' '.join(value.split())
        
        fixed_options[key] = value
    
    return fixed_options


def main():
    """主函数"""
    db: Session = SessionLocal()
    
    try:
        # 获取所有练习题
        exercises = db.query(Exercise).all()
        
        logger.info(f"Found {len(exercises)} exercises to check")
        
        fixed_count = 0
        
        for exercise in exercises:
            original_question = exercise.question_text
            original_options = exercise.options
            
            # 修复题目文本
            fixed_question = fix_question_text(exercise.question_text, exercise.options)
            
            # 修复选项（仅针对选择题）
            fixed_options = None
            if exercise.question_type == QuestionType.CHOICE and exercise.options:
                fixed_options = fix_options(exercise.options)
            
            # 检查是否有变化
            question_changed = fixed_question != original_question
            options_changed = fixed_options != original_options if fixed_options else False
            
            if question_changed or options_changed:
                logger.info(f"\nFixing exercise {exercise.id}:")
                
                if question_changed:
                    logger.info(f"  Original question: {original_question[:100]}...")
                    logger.info(f"  Fixed question: {fixed_question[:100]}...")
                    exercise.question_text = fixed_question
                
                if options_changed:
                    logger.info(f"  Original options: {original_options}")
                    logger.info(f"  Fixed options: {fixed_options}")
                    exercise.options = fixed_options
                
                fixed_count += 1
        
        if fixed_count > 0:
            logger.info(f"\nCommitting changes for {fixed_count} exercises...")
            db.commit()
            logger.info("✅ Changes committed successfully")
        else:
            logger.info("\n✅ No exercises need fixing")
        
        logger.info(f"\nSummary:")
        logger.info(f"  Total exercises: {len(exercises)}")
        logger.info(f"  Fixed exercises: {fixed_count}")
        
    except Exception as e:
        logger.error(f"Error: {e}", exc_info=True)
        db.rollback()
        sys.exit(1)
    finally:
        db.close()


if __name__ == "__main__":
    main()
