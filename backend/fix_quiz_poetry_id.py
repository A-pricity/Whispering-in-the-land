"""
修复 quizzes 表的 poetry_id 字段，允许为 NULL
这样综合测验就可以不指定单一诗词
"""
import sys
sys.path.insert(0, '.')

from sqlalchemy import text
from database import engine

def fix_poetry_id_nullable():
    """修改 poetry_id 字段为可空"""
    try:
        with engine.connect() as conn:
            # 修改字段为可空
            conn.execute(text("""
                ALTER TABLE quizzes 
                ALTER COLUMN poetry_id DROP NOT NULL;
            """))
            conn.commit()
            print("✅ 成功修改 quizzes.poetry_id 字段为可空")
            
            # 验证修改
            result = conn.execute(text("""
                SELECT column_name, is_nullable 
                FROM information_schema.columns 
                WHERE table_name = 'quizzes' 
                AND column_name = 'poetry_id';
            """))
            row = result.fetchone()
            if row:
                print(f"✅ 验证成功: poetry_id is_nullable = {row[1]}")
            
    except Exception as e:
        print(f"❌ 修改失败: {e}")
        return False
    
    return True

if __name__ == "__main__":
    print("开始修复数据库...")
    if fix_poetry_id_nullable():
        print("\n✅ 数据库修复完成！现在可以创建综合测验了。")
    else:
        print("\n❌ 数据库修复失败，请检查错误信息。")
