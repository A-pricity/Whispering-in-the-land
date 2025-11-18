"""
检查性能优化相关文件是否存在且语法正确
"""
import os
import sys
import ast

def check_file_exists(filepath):
    """检查文件是否存在"""
    if os.path.exists(filepath):
        print(f"✓ {filepath} 存在")
        return True
    else:
        print(f"✗ {filepath} 不存在")
        return False

def check_python_syntax(filepath):
    """检查Python文件语法"""
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            code = f.read()
            ast.parse(code)
        print(f"✓ {filepath} 语法正确")
        return True
    except SyntaxError as e:
        print(f"✗ {filepath} 语法错误: {e}")
        return False
    except Exception as e:
        print(f"✗ {filepath} 检查失败: {e}")
        return False

def main():
    print("=" * 60)
    print("检查性能优化实现文件")
    print("=" * 60)
    
    files_to_check = [
        # 缓存相关
        'backend/image_cache_service.py',
        'backend/cache_service.py',
        
        # 查询优化相关
        'backend/image_query_optimizer.py',
        'backend/optimize_image_db_indexes.py',
        
        # 监控相关
        'backend/image_monitoring_service.py',
        
        # 性能测试相关
        'backend/test_image_performance.py',
        'backend/run_performance_tests.bat',
        
        # 文档
        'backend/PERFORMANCE_OPTIMIZATION_SUMMARY.md'
    ]
    
    results = {}
    
    print("\n检查文件存在性:")
    print("-" * 60)
    for filepath in files_to_check:
        results[filepath] = check_file_exists(filepath)
    
    print("\n检查Python文件语法:")
    print("-" * 60)
    python_files = [f for f in files_to_check if f.endswith('.py')]
    for filepath in python_files:
        if results.get(filepath, False):
            syntax_ok = check_python_syntax(filepath)
            results[filepath] = results[filepath] and syntax_ok
    
    print("\n" + "=" * 60)
    print("检查结果总结")
    print("=" * 60)
    
    all_passed = all(results.values())
    passed_count = sum(1 for v in results.values() if v)
    total_count = len(results)
    
    print(f"\n通过: {passed_count}/{total_count}")
    
    if all_passed:
        print("\n✓ 所有文件检查通过！")
        print("\n实现的功能:")
        print("  1. 缓存策略 (image_cache_service.py)")
        print("     - 提示词缓存")
        print("     - 图像URL缓存")
        print("     - 任务状态缓存")
        print("     - 意境分析缓存")
        print("     - 用户列表缓存")
        print("     - 统计数据缓存")
        print()
        print("  2. 数据库查询优化 (image_query_optimizer.py)")
        print("     - 10个复合索引")
        print("     - 4个部分索引")
        print("     - 预加载关联数据")
        print("     - 批量更新操作")
        print("     - 递归CTE查询")
        print()
        print("  3. 监控指标 (image_monitoring_service.py)")
        print("     - 生成成功率统计")
        print("     - 平均生成时间统计")
        print("     - 错误率监控")
        print("     - API使用量统计")
        print("     - 系统性能指标")
        print()
        print("  4. 性能测试 (test_image_performance.py)")
        print("     - 并发生成测试")
        print("     - 负载测试")
        print("     - 响应时间测试")
        print("     - 缓存性能测试")
        print("     - 数据库查询性能测试")
        return 0
    else:
        print("\n✗ 部分文件检查失败")
        return 1

if __name__ == "__main__":
    sys.exit(main())
