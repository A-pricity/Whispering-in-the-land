"""
更新FunctionType枚举，添加语音合成和语音识别支持
"""
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import text
from database import engine

def update_function_type_enum():
    """更新FunctionType枚举类型"""
    print("="*60)
    print("更新FunctionType枚举类型")
    print("="*60)
    
    try:
        with engine.connect() as conn:
            # 检查当前枚举值
            print("\n检查当前枚举值...")
            result = conn.execute(text(
                "SELECT enumlabel FROM pg_enum WHERE enumtypid = 'functiontype'::regtype ORDER BY enumsortorder"
            ))
            current_values = [row[0] for row in result]
            print(f"当前值: {current_values}")
            
            # 添加新的枚举值
            print("\n添加新的枚举值...")
            
            if 'speech_synthesis' not in current_values:
                conn.execute(text("ALTER TYPE functiontype ADD VALUE 'speech_synthesis'"))
                conn.commit()
                print("  ✓ 添加 speech_synthesis")
            else:
                print("  ⊘ speech_synthesis 已存在")
            
            if 'speech_recognition' not in current_values:
                conn.execute(text("ALTER TYPE functiontype ADD VALUE 'speech_recognition'"))
                conn.commit()
                print("  ✓ 添加 speech_recognition")
            else:
                print("  ⊘ speech_recognition 已存在")
            
            # 验证更新
            print("\n验证更新...")
            result = conn.execute(text(
                "SELECT enumlabel FROM pg_enum WHERE enumtypid = 'functiontype'::regtype ORDER BY enumsortorder"
            ))
            updated_values = [row[0] for row in result]
            print(f"更新后的值: {updated_values}")
            
            print("\n" + "="*60)
            print("更新完成！")
            print("="*60)
            
    except Exception as e:
        print(f"\n更新失败：{e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    print("="*60)
    print("FunctionType枚举更新工具")
    print("将添加 speech_synthesis 和 speech_recognition 支持")
    print("="*60)
    print()
    
    update_function_type_enum()
