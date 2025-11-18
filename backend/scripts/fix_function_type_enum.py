"""
修复FunctionType枚举值的大小写问题
将小写的枚举值改为大写，保持一致性
"""
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import text
from database import engine

def fix_function_type_enum():
    """修复枚举值的大小写"""
    print("="*60)
    print("修复FunctionType枚举值")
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
            
            # 删除小写的枚举值
            print("\n删除小写的枚举值...")
            if 'speech_synthesis' in current_values:
                # 先删除旧值
                conn.execute(text("""
                    DELETE FROM pg_enum 
                    WHERE enumlabel = 'speech_synthesis' 
                    AND enumtypid = 'functiontype'::regtype
                """))
                conn.commit()
                print("  ✓ 删除 speech_synthesis")
            
            if 'speech_recognition' in current_values:
                conn.execute(text("""
                    DELETE FROM pg_enum 
                    WHERE enumlabel = 'speech_recognition' 
                    AND enumtypid = 'functiontype'::regtype
                """))
                conn.commit()
                print("  ✓ 删除 speech_recognition")
            
            # 添加大写的枚举值
            print("\n添加大写的枚举值...")
            
            # 检查是否已存在大写值
            result = conn.execute(text(
                "SELECT enumlabel FROM pg_enum WHERE enumtypid = 'functiontype'::regtype ORDER BY enumsortorder"
            ))
            current_values = [row[0] for row in result]
            
            if 'SPEECH_SYNTHESIS' not in current_values:
                conn.execute(text("ALTER TYPE functiontype ADD VALUE 'SPEECH_SYNTHESIS'"))
                conn.commit()
                print("  ✓ 添加 SPEECH_SYNTHESIS")
            else:
                print("  ⊘ SPEECH_SYNTHESIS 已存在")
            
            if 'SPEECH_RECOGNITION' not in current_values:
                conn.execute(text("ALTER TYPE functiontype ADD VALUE 'SPEECH_RECOGNITION'"))
                conn.commit()
                print("  ✓ 添加 SPEECH_RECOGNITION")
            else:
                print("  ⊘ SPEECH_RECOGNITION 已存在")
            
            # 验证更新
            print("\n验证更新...")
            result = conn.execute(text(
                "SELECT enumlabel FROM pg_enum WHERE enumtypid = 'functiontype'::regtype ORDER BY enumsortorder"
            ))
            updated_values = [row[0] for row in result]
            print(f"更新后的值: {updated_values}")
            
            print("\n" + "="*60)
            print("修复完成！")
            print("="*60)
            
    except Exception as e:
        print(f"\n修复失败：{e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    print("="*60)
    print("FunctionType枚举修复工具")
    print("将小写枚举值改为大写，保持一致性")
    print("="*60)
    print()
    
    fix_function_type_enum()
