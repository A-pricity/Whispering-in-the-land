"""
临时测试脚本 - 直接调用测验结果函数
"""
import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

from database import SessionLocal
from models import User, QuizRecord
from uuid import UUID

def test_quiz_result():
    """测试测验结果查询"""
    db = SessionLocal()
    
    try:
        quiz_record_id = UUID("0c30f517-d00f-461e-bbaa-34af228b09d0")
        
        print(f"查询测验记录: {quiz_record_id}")
        
        # 查询测验记录
        quiz_record = db.query(QuizRecord).filter(
            QuizRecord.id == quiz_record_id
        ).first()
        
        if not quiz_record:
            print("❌ 测验记录不存在")
            return
        
        print(f"✅ 找到测验记录")
        print(f"   用户ID: {quiz_record.user_id}")
        print(f"   分数: {quiz_record.score}")
        print(f"   总题数: {quiz_record.total_questions}")
        print(f"   正确数: {quiz_record.correct_count}")
        print(f"   完成时间: {quiz_record.completed_at}")
        
        # 查询答案
        from models import QuizAnswer
        answers = db.query(QuizAnswer).filter(
            QuizAnswer.quiz_record_id == quiz_record.id
        ).all()
        
        print(f"\n答案数量: {len(answers)}")
        
        # 查询题目
        from models import Exercise
        from sqlalchemy.orm import joinedload
        
        question_ids = [ans.question_id for ans in answers]
        if question_ids:
            exercises = db.query(Exercise).options(
                joinedload(Exercise.poetry)
            ).filter(Exercise.id.in_(question_ids)).all()
            
            print(f"题目数量: {len(exercises)}")
            
            # 构建响应
            results = []
            for ans in answers:
                exercise = next((ex for ex in exercises if ex.id == ans.question_id), None)
                if exercise:
                    result = {
                        "question_id": ans.question_id,
                        "question_text": exercise.question_text,
                        "question_type": exercise.question_type.value,
                        "options": exercise.options,
                        "student_answer": ans.student_answer,
                        "is_correct": ans.is_correct,
                        "correct_answer": exercise.correct_answer,
                        "explanation": ans.explanation or exercise.explanation,
                        "ai_graded": ans.explanation is not None
                    }
                    results.append(result)
                    print(f"\n题目 {len(results)}:")
                    print(f"   类型: {result['question_type']}")
                    print(f"   正确: {result['is_correct']}")
                else:
                    print(f"\n⚠️  题目 {ans.question_id} 不存在")
            
            print(f"\n✅ 成功构建 {len(results)} 个结果")
            
            # 测试序列化
            from schemas import QuizResultResponse
            try:
                response_data = QuizResultResponse(
                    quiz_record_id=quiz_record.id,
                    score=quiz_record.score,
                    total_questions=quiz_record.total_questions,
                    correct_count=quiz_record.correct_count,
                    completed_at=quiz_record.completed_at,
                    results=results
                )
                print("\n✅ Pydantic 序列化成功")
                
                # 测试 model_dump 转换
                response_dict = response_data.model_dump()
                print("✅ model_dump() 转换成功")
                
            except Exception as e:
                print(f"\n❌ 序列化失败: {e}")
                import traceback
                traceback.print_exc()
        
    except Exception as e:
        print(f"❌ 错误: {e}")
        import traceback
        traceback.print_exc()
    finally:
        db.close()


if __name__ == "__main__":
    test_quiz_result()
