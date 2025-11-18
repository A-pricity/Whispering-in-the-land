"""
验证课程设计搜索和筛选功能的快速测试脚本
"""
import requests
import json

# 配置
BASE_URL = "http://localhost:8000"
API_BASE = f"{BASE_URL}/api/v1"

def test_api_structure():
    """
    测试API响应结构（不需要认证）
    """
    print("=" * 60)
    print("验证课程设计搜索和筛选API结构")
    print("=" * 60)
    
    # 测试1: 检查API文档
    print("\n1. 检查API文档是否包含新的响应模型")
    response = requests.get(f"{BASE_URL}/docs")
    print(f"状态码: {response.status_code}")
    if response.status_code == 200:
        print("✓ API文档可访问")
    else:
        print("✗ API文档不可访问")
    
    # 测试2: 检查OpenAPI规范
    print("\n2. 检查OpenAPI规范")
    response = requests.get(f"{BASE_URL}/openapi.json")
    print(f"状态码: {response.status_code}")
    if response.status_code == 200:
        openapi_spec = response.json()
        
        # 检查课程设计列表端点
        if "/api/v1/course-designs" in openapi_spec.get("paths", {}):
            endpoint = openapi_spec["paths"]["/api/v1/course-designs"]
            if "get" in endpoint:
                get_method = endpoint["get"]
                
                # 检查参数
                params = {p["name"]: p for p in get_method.get("parameters", [])}
                
                print("\n  支持的查询参数:")
                if "grade" in params:
                    print("  ✓ grade (按学段筛选)")
                if "search" in params:
                    print("  ✓ search (搜索关键词)")
                if "sort" in params:
                    print("  ✓ sort (排序字段)")
                    if "description" in params["sort"]:
                        print(f"    描述: {params['sort']['description']}")
                if "order" in params:
                    print("  ✓ order (排序方向)")
                if "page" in params:
                    print("  ✓ page (页码)")
                if "page_size" in params:
                    print("  ✓ page_size (每页数量)")
                
                # 检查响应模型
                print("\n  响应模型:")
                responses = get_method.get("responses", {})
                if "200" in responses:
                    response_schema = responses["200"].get("content", {}).get("application/json", {}).get("schema", {})
                    if "$ref" in response_schema:
                        model_name = response_schema["$ref"].split("/")[-1]
                        print(f"  ✓ 使用模型: {model_name}")
                        
                        # 检查模型定义
                        if "components" in openapi_spec and "schemas" in openapi_spec["components"]:
                            if model_name in openapi_spec["components"]["schemas"]:
                                model_def = openapi_spec["components"]["schemas"][model_name]
                                properties = model_def.get("properties", {})
                                print(f"\n  模型字段:")
                                for prop_name in properties:
                                    print(f"    - {prop_name}")
        else:
            print("  ✗ 未找到课程设计列表端点")
    else:
        print("✗ 无法获取OpenAPI规范")
    
    print("\n" + "=" * 60)
    print("API结构验证完成")
    print("=" * 60)
    print("\n提示: 要进行完整的功能测试，请运行 test_course_design_search.py")
    print("并提供有效的教师账号凭据。")


if __name__ == "__main__":
    test_api_structure()
