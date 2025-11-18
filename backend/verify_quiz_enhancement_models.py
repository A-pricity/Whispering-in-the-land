"""
验证测验增强功能的数据库模型
"""
import sys
from sqlalchemy import inspect
from database import engine
from models import Quiz, QuizPoetry, QuizQuestion

def verify_models():
    """验证模型定义"""
    print("验证测验增强功能的数据库模型...")
    
    # 检查 Quiz 模型的新字段
    print("\n1. 检查 Quiz 模型:")
    quiz_columns = [c.name for c in Quiz.__table__.columns]
    required_quiz_fields = ['quiz_type', 'total_score', 'pass_score']
    
    for field in required_quiz_fields:
        if field in quiz_columns:
            print(f"   ✓ {field} 字段存在")
        else:
            print(f"   ✗ {field} 字段缺失")
            return False
    
    # 检查 poetry_id 是否可为空
    poetry_id_col = Quiz.__table__.columns.get('poetry_id')
    if poetry_id_col is not None and poetry_id_col.nullable:
        print(f"   ✓ poetry_id 字段可为空（支持综合测验）")
    else:
        print(f"   ✗ poetry_id 字段应该可为空")
        return False
    
    # 检查 QuizPoetry 模型
    print("\n2. 检查 QuizPoetry 模型:")
    quiz_poetry_columns = [c.name for c in QuizPoetry.__table__.columns]
    required_quiz_poetry_fields = ['id', 'quiz_id', 'poetry_id', 'created_at']
    
    for field in required_quiz_poetry_fields:
        if field in quiz_poetry_columns:
            print(f"   ✓ {field} 字段存在")
        else:
            print(f"   ✗ {field} 字段缺失")
            return False
    
    # 检查 QuizQuestion 模型的新字段
    print("\n3. 检查 QuizQuestion 模型:")
    quiz_question_columns = [c.name for c in QuizQuestion.__table__.columns]
    required_quiz_question_fields = ['poetry_id', 'source_exercise_id', 'order']
    
    for field in required_quiz_question_fields:
        if field in quiz_question_columns:
            print(f"   ✓ {field} 字段存在")
        else:
            print(f"   ✗ {field} 字段缺失")
            return False
    
    # 检查关系
    print("\n4. 检查模型关系:")
    
    # Quiz 的关系
    quiz_relationships = [r.key for r in inspect(Quiz).relationships]
    if 'poetries' in quiz_relationships:
        print(f"   ✓ Quiz.poetries 关系存在（多对多）")
    else:
        print(f"   ✗ Quiz.poetries 关系缺失")
        return False
    
    # QuizQuestion 的关系
    quiz_question_relationships = [r.key for r in inspect(QuizQuestion).relationships]
    if 'poetry' in quiz_question_relationships:
        print(f"   ✓ QuizQuestion.poetry 关系存在")
    else:
        print(f"   ✗ QuizQuestion.poetry 关系缺失")
        return False
    
    if 'source_exercise' in quiz_question_relationships:
        print(f"   ✓ QuizQuestion.source_exercise 关系存在")
    else:
        print(f"   ✗ QuizQuestion.source_exercise 关系缺失")
        return False
    
    print("\n✅ 所有模型验证通过！")
    return True

if __name__ == "__main__":
    try:
        success = verify_models()
        sys.exit(0 if success else 1)
    except Exception as e:
        print(f"\n❌ 验证失败: {str(e)}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
