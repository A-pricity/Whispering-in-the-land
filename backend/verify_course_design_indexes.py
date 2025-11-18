"""
验证课程设计表的索引是否已创建
"""
import sys
from sqlalchemy import create_engine, inspect, text
from config import settings

def verify_indexes():
    """验证课程设计表的索引"""
    try:
        # 创建数据库连接
        engine = create_engine(settings.DATABASE_URL)
        inspector = inspect(engine)
        
        # 获取 course_designs 表的索引
        indexes = inspector.get_indexes('course_designs')
        
        print("=" * 60)
        print("课程设计表 (course_designs) 的索引:")
        print("=" * 60)
        
        # 期望的索引
        expected_indexes = {
            'idx_course_designs_theme': ['theme'],
            'idx_course_designs_grade_level': ['grade_level'],
            'idx_course_designs_created_at': ['created_at'],
            'idx_course_designs_user_id': ['user_id'],
            'idx_course_designs_user_created': ['user_id', 'created_at'],
            'idx_course_designs_user_grade': ['user_id', 'grade_level']
        }
        
        found_indexes = {}
        
        for idx in indexes:
            index_name = idx['name']
            column_names = idx['column_names']
            unique = idx['unique']
            
            print(f"\n索引名称: {index_name}")
            print(f"  列: {', '.join(column_names)}")
            print(f"  唯一: {unique}")
            
            found_indexes[index_name] = column_names
        
        print("\n" + "=" * 60)
        print("索引验证结果:")
        print("=" * 60)
        
        all_found = True
        for expected_name, expected_cols in expected_indexes.items():
            if expected_name in found_indexes:
                if found_indexes[expected_name] == expected_cols:
                    print(f"✓ {expected_name}: 已创建且正确")
                else:
                    print(f"✗ {expected_name}: 列不匹配")
                    print(f"  期望: {expected_cols}")
                    print(f"  实际: {found_indexes[expected_name]}")
                    all_found = False
            else:
                print(f"✗ {expected_name}: 未找到")
                all_found = False
        
        # 测试查询性能
        print("\n" + "=" * 60)
        print("测试查询性能:")
        print("=" * 60)
        
        with engine.connect() as conn:
            # 测试按主题搜索
            result = conn.execute(text("""
                EXPLAIN ANALYZE 
                SELECT * FROM course_designs 
                WHERE theme LIKE '%古诗%'
                LIMIT 10
            """))
            print("\n查询 1: 按主题搜索")
            for row in result:
                print(f"  {row[0]}")
            
            # 测试按年级筛选 (使用正确的枚举值)
            result = conn.execute(text("""
                EXPLAIN ANALYZE 
                SELECT * FROM course_designs 
                WHERE grade_level = 'PRIMARY'
                LIMIT 10
            """))
            print("\n查询 2: 按年级筛选")
            for row in result:
                print(f"  {row[0]}")
            
            # 测试按创建时间排序
            result = conn.execute(text("""
                EXPLAIN ANALYZE 
                SELECT * FROM course_designs 
                ORDER BY created_at DESC
                LIMIT 10
            """))
            print("\n查询 3: 按创建时间排序")
            for row in result:
                print(f"  {row[0]}")
            
            # 测试复合查询（年级 + 时间排序）
            result = conn.execute(text("""
                EXPLAIN ANALYZE 
                SELECT * FROM course_designs 
                WHERE grade_level = 'MIDDLE'
                ORDER BY created_at DESC
                LIMIT 10
            """))
            print("\n查询 4: 年级筛选 + 时间排序")
            for row in result:
                print(f"  {row[0]}")
        
        print("\n" + "=" * 60)
        if all_found:
            print("✓ 所有索引已成功创建!")
            return 0
        else:
            print("✗ 部分索引缺失或不正确")
            return 1
            
    except Exception as e:
        print(f"错误: {e}")
        import traceback
        traceback.print_exc()
        return 1

if __name__ == "__main__":
    sys.exit(verify_indexes())
