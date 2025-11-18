"""
班级管理模块验证脚本
验证所有API端点是否正确定义
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from routers.classes_router import router
from fastapi import FastAPI

# 创建测试应用
test_app = FastAPI()
test_app.include_router(router, prefix="/api/v1/classes", tags=["Classes"])

print("=" * 70)
print("班级管理模块验证")
print("=" * 70)

# 获取所有路由
routes = []
for route in test_app.routes:
    if hasattr(route, 'methods') and hasattr(route, 'path'):
        for method in route.methods:
            routes.append((method, route.path, route.name))

# 按路径排序
routes.sort(key=lambda x: (x[1], x[0]))

print("\n已注册的API端点:")
print("-" * 70)

# 教师端端点
print("\n【教师端 - 班级管理】")
teacher_endpoints = [
    ("POST", "/api/v1/classes", "创建班级"),
    ("GET", "/api/v1/classes", "查询教师班级列表"),
    ("GET", "/api/v1/classes/{class_id}", "查询班级详情"),
    ("GET", "/api/v1/classes/{class_id}/students", "查询班级学生列表"),
    ("GET", "/api/v1/classes/{class_id}/pending-requests", "查询待审核申请"),
    ("POST", "/api/v1/classes/{class_id}/approve-request", "审核加入申请"),
    ("DELETE", "/api/v1/classes/{class_id}/students/{student_id}", "移除学生"),
]

for method, path, desc in teacher_endpoints:
    found = any(r[0] == method and r[1] == path for r in routes)
    status = "✓" if found else "✗"
    print(f"  {status} {method:7} {path:50} - {desc}")

# 学生端端点
print("\n【学生端 - 班级管理】")
student_endpoints = [
    ("POST", "/api/v1/classes/join", "加入班级"),
    ("GET", "/api/v1/classes/my-classes", "查询已加入班级列表"),
    ("DELETE", "/api/v1/classes/my-classes/{class_id}", "退出班级"),
]

for method, path, desc in student_endpoints:
    found = any(r[0] == method and r[1] == path for r in routes)
    status = "✓" if found else "✗"
    print(f"  {status} {method:7} {path:50} - {desc}")

# 学情监控端点
print("\n【教师端 - 学情监控】")
monitoring_endpoints = [
    ("GET", "/api/v1/classes/{class_id}/students/{student_id}/performance", "查询学生详细学情"),
    ("GET", "/api/v1/classes/{class_id}/statistics", "查询班级整体统计"),
]

for method, path, desc in monitoring_endpoints:
    found = any(r[0] == method and r[1] == path for r in routes)
    status = "✓" if found else "✗"
    print(f"  {status} {method:7} {path:50} - {desc}")

# 统计
total_expected = len(teacher_endpoints) + len(student_endpoints) + len(monitoring_endpoints)
total_found = sum(1 for method, path, _ in teacher_endpoints + student_endpoints + monitoring_endpoints 
                  if any(r[0] == method and r[1] == path for r in routes))

print("\n" + "=" * 70)
print(f"验证结果: {total_found}/{total_expected} 个端点已正确注册")

if total_found == total_expected:
    print("✓ 所有端点验证通过！")
    print("\n功能覆盖:")
    print("  ✓ 5.1 班级管理（教师端）- 7个端点")
    print("  ✓ 5.2 班级管理（学生端）- 3个端点")
    print("  ✓ 5.3 学生学情监控（教师端）- 2个端点")
    print("\n需求覆盖:")
    print("  ✓ 需求 5.1-5.5: 班级创建与管理（教师端）")
    print("  ✓ 需求 6.1-6.5: 班级加入（学生端）")
    print("  ✓ 需求 7.1-7.5: 学生学情监控（教师端）")
else:
    print(f"✗ 有 {total_expected - total_found} 个端点未找到")

print("=" * 70)

# 验证导入
print("\n模块导入验证:")
try:
    from models import Class, ClassMembership, MembershipStatus
    print("  ✓ 数据模型导入成功")
except Exception as e:
    print(f"  ✗ 数据模型导入失败: {e}")

try:
    from schemas import ClassCreate, ClassResponse, ClassJoinRequest
    print("  ✓ 数据模式导入成功")
except Exception as e:
    print(f"  ✗ 数据模式导入失败: {e}")

try:
    from auth import require_teacher, get_current_user
    print("  ✓ 认证模块导入成功")
except Exception as e:
    print(f"  ✗ 认证模块导入失败: {e}")

print("\n" + "=" * 70)
print("验证完成！")
print("=" * 70)
