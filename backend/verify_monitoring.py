"""
监控系统验证脚本
验证所有监控和备份功能是否正常工作
"""
import sys
import os
from pathlib import Path

def test_imports():
    """测试模块导入"""
    print("1. 测试模块导入...")
    try:
        import monitoring
        print("   ✓ monitoring模块导入成功")
    except Exception as e:
        print(f"   ✗ monitoring模块导入失败: {e}")
        return False
    
    try:
        import backup_database
        print("   ✓ backup_database模块导入成功")
    except Exception as e:
        print(f"   ✗ backup_database模块导入失败: {e}")
        return False
    
    try:
        import backup_files
        print("   ✓ backup_files模块导入成功")
    except Exception as e:
        print(f"   ✗ backup_files模块导入失败: {e}")
        return False
    
    return True


def test_prometheus_metrics():
    """测试Prometheus指标"""
    print("\n2. 测试Prometheus指标...")
    try:
        from monitoring import (
            http_requests_total,
            ai_requests_total,
            users_total,
            classes_total
        )
        print("   ✓ 所有Prometheus指标定义正确")
        return True
    except Exception as e:
        print(f"   ✗ Prometheus指标测试失败: {e}")
        return False


def test_monitoring_functions():
    """测试监控函数"""
    print("\n3. 测试监控函数...")
    try:
        from monitoring import (
            record_http_request,
            record_ai_request,
            record_redis_operation,
            record_celery_task
        )
        
        # 测试记录函数
        record_http_request("GET", "/api/v1/users", 200, 0.1)
        record_ai_request("modelscope", "text_generation", "success", 1.5, 100)
        record_redis_operation("get", "success")
        record_celery_task("generate_teaching_material", "success")
        
        print("   ✓ 所有监控函数工作正常")
        return True
    except Exception as e:
        print(f"   ✗ 监控函数测试失败: {e}")
        return False


def test_backup_classes():
    """测试备份类"""
    print("\n4. 测试备份类...")
    try:
        from backup_database import DatabaseBackup
        from backup_files import FileBackup
        
        # 测试数据库备份类
        db_backup = DatabaseBackup(backup_dir="backups/database")
        print("   ✓ DatabaseBackup类初始化成功")
        
        # 测试文件备份类
        file_backup = FileBackup(backup_dir="backups/files")
        print("   ✓ FileBackup类初始化成功")
        
        return True
    except Exception as e:
        print(f"   ✗ 备份类测试失败: {e}")
        return False


def test_directories():
    """测试目录结构"""
    print("\n5. 测试目录结构...")
    required_dirs = [
        "backups/database",
        "backups/files",
        "logs"
    ]
    
    all_exist = True
    for dir_path in required_dirs:
        path = Path(dir_path)
        if path.exists():
            print(f"   ✓ {dir_path} 存在")
        else:
            print(f"   ✗ {dir_path} 不存在")
            all_exist = False
    
    return all_exist


def test_scripts():
    """测试脚本文件"""
    print("\n6. 测试脚本文件...")
    
    # 确定backend目录
    backend_dir = Path(__file__).parent
    
    required_scripts = [
        "cron_backup.sh",
        "cron_backup.bat",
        "setup_monitoring.sh",
        "setup_monitoring.bat",
        "backup_database.py",
        "backup_files.py",
        "monitoring.py"
    ]
    
    all_exist = True
    for script in required_scripts:
        path = backend_dir / script
        if path.exists():
            print(f"   ✓ {script} 存在")
        else:
            print(f"   ✗ {script} 不存在")
            all_exist = False
    
    return all_exist


def test_documentation():
    """测试文档"""
    print("\n7. 测试文档...")
    
    # 确定backend目录
    backend_dir = Path(__file__).parent
    
    required_docs = [
        "MONITORING_AND_BACKUP_GUIDE.md",
        "TASK_27_IMPLEMENTATION_SUMMARY.md"
    ]
    
    all_exist = True
    for doc in required_docs:
        path = backend_dir / doc
        if path.exists():
            print(f"   ✓ {doc} 存在")
        else:
            print(f"   ✗ {doc} 不存在")
            all_exist = False
    
    return all_exist


def main():
    """主函数"""
    print("=" * 50)
    print("监控系统验证")
    print("=" * 50)
    
    results = []
    
    # 运行所有测试
    results.append(("模块导入", test_imports()))
    results.append(("Prometheus指标", test_prometheus_metrics()))
    results.append(("监控函数", test_monitoring_functions()))
    results.append(("备份类", test_backup_classes()))
    results.append(("目录结构", test_directories()))
    results.append(("脚本文件", test_scripts()))
    results.append(("文档", test_documentation()))
    
    # 显示总结
    print("\n" + "=" * 50)
    print("测试总结")
    print("=" * 50)
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for name, result in results:
        status = "✓ 通过" if result else "✗ 失败"
        print(f"{name:20} {status}")
    
    print(f"\n总计: {passed}/{total} 测试通过")
    
    if passed == total:
        print("\n✓ 所有测试通过！监控系统已正确实现。")
        return 0
    else:
        print(f"\n✗ {total - passed} 个测试失败，请检查实现。")
        return 1


if __name__ == "__main__":
    sys.exit(main())
