"""
测试错题本统计逻辑
"""
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from models import WrongQuestion, Exercise
from database import DATABASE_URL

# 创建数据库连接
engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(bind=engine)
db = SessionLocal()

try:
    # 查询所有错题
    all_wrong = db.query(WrongQuestion).all()
    print(f"总错题数: {len(all_wrong)}")
    
    # 统计已掌握数量
    mastered = db.query(WrongQuestion).filter(WrongQuestion.is_mastered == True).all()
    print(f"已掌握数量: {len(mastered)}")
    
    # 统计未掌握数量
    not_mastered = db.query(WrongQuestion).filter(WrongQuestion.is_mastered == False).all()
    print(f"未掌握数量: {len(not_mastered)}")
    
    # 显示每个错题的状态
    print("\n错题详情:")
    for wq in all_wrong:
        exercise = db.query(Exercise).filter(Exercise.id == wq.question_id).first()
        print(f"  ID: {wq.id}, 题目: {exercise.question_text[:30] if exercise else 'N/A'}..., 已掌握: {wq.is_mastered}")
        
finally:
    db.close()
