"""验证枚举类型是否已更新"""
from sqlalchemy import create_engine, text
from config import settings

engine = create_engine(settings.DATABASE_URL)

with engine.connect() as conn:
    # 检查 ServiceProvider 枚举
    result = conn.execute(text("SELECT enum_range(NULL::serviceprovider)"))
    print('ServiceProvider 枚举值:', result.scalar())
    
    # 检查 FunctionType 枚举
    result = conn.execute(text("SELECT enum_range(NULL::functiontype)"))
    print('FunctionType 枚举值:', result.scalar())
    
    # 检查现有数据
    result = conn.execute(text("SELECT COUNT(*) FROM api_keys"))
    count = result.scalar()
    print(f'\napi_keys 表中的记录数: {count}')
    
    if count > 0:
        result = conn.execute(text("SELECT provider, function_type FROM api_keys LIMIT 5"))
        print('\n前5条记录:')
        for row in result:
            print(f'  provider: {row[0]}, function_type: {row[1]}')

print('\n✓ 枚举类型验证完成')
