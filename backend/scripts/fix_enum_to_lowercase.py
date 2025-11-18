"""
将FunctionType枚举值全部改为小写
保持与代码和前端的一致性
"""
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import text
from database import engine

def fix_enum_to_lowercase():
    """将枚举值改为小写"""
    print("="*60)
    print("修复FunctionType枚举值为小写")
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
            
            # 映射关系
            mappings = {
                'TEXT_GENERATION': 'text_generation',
                'IMAGE_GENERATION': 'image_generation',
                'SPEECH_SYNTHESIS': 'speech_synthesis',
                'SPEECH_RECOGNITION': 'speech_recognition'
            }
            
            print("\n开始转换...")
            
            for old_value, new_value in mappings.items():
                if old_value in current_values:
                    # 检查新值是否已存在
                    if new_value not in current_values:
                        # 添加新值
                        conn.execute(text(f"ALTER TYPE functiontype ADD VALUE '{new_value}'"))
                        conn.commit()
                        print(f"  ✓ 添加 {new_value}")
                        
                        # 更新使用旧值的记录
                        conn.execute(text(f"""
                            UPDATE api_keys 
                            SET function_type = '{new_value}' 
                            WHERE function_type = '{old_value}'
                        """))
                        conn.commit()
                        print(f"  ✓ 更新记录 {old_value} -> {new_value}")
                        
                        # 删除旧值
                        conn.execute(text(f"""
                            DELETE FROM pg_enum 
                            WHERE enumlabel = '{old_value}' 
                            AND enumtypid = 'functiontype'::regtype
                        """))
                        conn.commit()
                        print(f"  ✓ 删除 {old_value}")
                    else:
                        print(f"  ⊘ {new_value} 已存在，跳过 {old_value}")
            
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
    print("FunctionType枚举小写转换工具")
    print("将所有枚举值改为小写，保持一致性")
    print("="*60)
    print()
    
    fix_enum_to_lowercase()
