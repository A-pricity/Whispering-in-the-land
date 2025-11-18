"""
管理员模块测试

运行此脚本测试管理员模块的基本功能
"""
import sys
import os

# 添加backend目录到Python路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def test_imports():
    """测试所有模块是否可以正常导入"""
    print("Testing imports...")
    
    try:
        from routers.admin_router import router
        print("✓ Admin router imported successfully")
    except Exception as e:
        print(f"✗ Failed to import admin router: {e}")
        return False
    
    try:
        from schemas import (
            GradeLevelDataCreate,
            GradeLevelDataUpdate,
            GradeLevelDataResponse,
            TextbookVersionCreate,
            TextbookVersionUpdate,
            TextbookVersionResponse
        )
        print("✓ Admin schemas imported successfully")
    except Exception as e:
        print(f"✗ Failed to import admin schemas: {e}")
        return False
    
    try:
        from rbac_utils import require_role
        print("✓ RBAC utils imported successfully")
    except Exception as e:
        print(f"✗ Failed to import RBAC utils: {e}")
        return False
    
    try:
        from models import GradeLevelData, TextbookVersion
        print("✓ Admin models imported successfully")
    except Exception as e:
        print(f"✗ Failed to import admin models: {e}")
        return False
    
    return True


def test_schema_validation():
    """测试Pydantic模式验证"""
    print("\nTesting schema validation...")
    
    try:
        from schemas import GradeLevelDataCreate, TextbookVersionCreate
        
        # 测试学段数据创建模式
        grade_data = GradeLevelDataCreate(
            name="primary",
            display_name="小学",
            order=1
        )
        print(f"✓ GradeLevelDataCreate validation passed: {grade_data.name}")
        
        # 测试教材版本创建模式
        textbook_data = TextbookVersionCreate(
            name="renjiao",
            display_name="人教版",
            publisher="人民教育出版社"
        )
        print(f"✓ TextbookVersionCreate validation passed: {textbook_data.name}")
        
        return True
    except Exception as e:
        print(f"✗ Schema validation failed: {e}")
        return False


def test_router_endpoints():
    """测试路由端点是否正确定义"""
    print("\nTesting router endpoints...")
    
    try:
        from routers.admin_router import router
        
        # 获取所有路由
        routes = [route.path for route in router.routes]
        
        expected_routes = [
            "/users",
            "/users/{user_id}",
            "/users/{user_id}/role",
            "/stats",
            "/grade-levels",
            "/grade-levels/{grade_level_id}",
            "/textbook-versions",
            "/textbook-versions/{textbook_id}"
        ]
        
        for expected_route in expected_routes:
            if expected_route in routes:
                print(f"✓ Route found: {expected_route}")
            else:
                print(f"✗ Route missing: {expected_route}")
                return False
        
        return True
    except Exception as e:
        print(f"✗ Router endpoint test failed: {e}")
        return False


def main():
    """主测试函数"""
    print("=" * 60)
    print("Admin Module Test Suite")
    print("=" * 60)
    
    all_passed = True
    
    # 测试导入
    if not test_imports():
        all_passed = False
    
    # 测试模式验证
    if not test_schema_validation():
        all_passed = False
    
    # 测试路由端点
    if not test_router_endpoints():
        all_passed = False
    
    print("\n" + "=" * 60)
    if all_passed:
        print("✓ All tests passed!")
        print("=" * 60)
        return 0
    else:
        print("✗ Some tests failed!")
        print("=" * 60)
        return 1


if __name__ == "__main__":
    sys.exit(main())
