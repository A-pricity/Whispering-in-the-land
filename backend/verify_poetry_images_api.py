"""
验证诗词图像生成API端点
"""
import sys
from fastapi.testclient import TestClient

# 导入主应用
from main import app

def verify_api_endpoints():
    """验证所有API端点是否正确注册"""
    
    print("=" * 60)
    print("诗词意境图像生成 API 端点验证")
    print("=" * 60)
    
    # 获取所有路由
    routes = []
    for route in app.routes:
        if hasattr(route, 'path') and hasattr(route, 'methods'):
            if '/poetry-images' in route.path:
                routes.append({
                    'path': route.path,
                    'methods': list(route.methods),
                    'name': route.name
                })
    
    # 按路径排序
    routes.sort(key=lambda x: x['path'])
    
    # 期望的端点
    expected_endpoints = [
        ('POST', '/api/v1/poetry-images/generate', '生成新图像'),
        ('GET', '/api/v1/poetry-images', '获取图像列表'),
        ('GET', '/api/v1/poetry-images/{image_id}', '获取图像详情'),
        ('PATCH', '/api/v1/poetry-images/{image_id}', '更新图像元数据'),
        ('DELETE', '/api/v1/poetry-images/{image_id}', '删除图像'),
        ('POST', '/api/v1/poetry-images/batch-delete', '批量删除图像'),
        ('GET', '/api/v1/poetry-images/{image_id}/versions', '获取图像版本历史'),
        ('POST', '/api/v1/poetry-images/{image_id}/share', '分享图像到班级'),
        ('POST', '/api/v1/poetry-images/{image_id}/regenerate', '重新生成图像'),
        ('POST', '/api/v1/poetry-images/{image_id}/refine', '微调图像'),
        ('POST', '/api/v1/poetry-images/{image_id}/inpaint', '局部重绘图像'),
        ('GET', '/api/v1/poetry-images/tasks/{task_id}', '查询任务状态'),
    ]
    
    print("\n已注册的端点:")
    print("-" * 60)
    
    found_endpoints = set()
    for route in routes:
        for method in route['methods']:
            if method != 'HEAD':  # 忽略HEAD方法
                endpoint_key = (method, route['path'])
                found_endpoints.add(endpoint_key)
                print(f"✓ {method:6} {route['path']}")
    
    print("\n" + "=" * 60)
    print("验证结果:")
    print("-" * 60)
    
    all_found = True
    missing_endpoints = []
    
    for method, path, description in expected_endpoints:
        endpoint_key = (method, path)
        if endpoint_key in found_endpoints:
            print(f"✓ {description:30} - {method:6} {path}")
        else:
            print(f"✗ {description:30} - {method:6} {path} [缺失]")
            missing_endpoints.append((method, path, description))
            all_found = False
    
    print("\n" + "=" * 60)
    
    if all_found:
        print("✓ 所有API端点已正确实现！")
        print(f"  总计: {len(expected_endpoints)} 个端点")
        return 0
    else:
        print(f"✗ 发现 {len(missing_endpoints)} 个缺失的端点:")
        for method, path, description in missing_endpoints:
            print(f"  - {description}: {method} {path}")
        return 1

if __name__ == "__main__":
    exit_code = verify_api_endpoints()
    sys.exit(exit_code)
