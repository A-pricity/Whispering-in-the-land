"""
诗词图像生成API简单测试 - 验证路由和基本功能
"""
import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch, Mock
import uuid

# 简单的应用测试，不涉及数据库
def test_router_import():
    """测试路由模块可以正常导入"""
    try:
        from routers.poetry_images_router import router
        assert router is not None
        print("✓ Poetry images router imported successfully")
    except Exception as e:
        pytest.fail(f"Failed to import poetry images router: {e}")


def test_schemas_import():
    """测试模式定义可以正常导入"""
    try:
        from schemas import (
            ImageGenerationRequest,
            ImageRegenerationRequest,
            ImageRefinementRequest,
            ImageInpaintRequest,
            ImageUpdateRequest,
            BatchDeleteRequest,
            ImageShareRequest,
            PoetryImageResponse,
            ImageTaskResponse,
            ImageListResponse,
            TaskCreationResponse
        )
        print("✓ All image generation schemas imported successfully")
    except Exception as e:
        pytest.fail(f"Failed to import schemas: {e}")


def test_service_import():
    """测试服务类可以正常导入"""
    try:
        from image_generation_service import ImageGenerationService
        print("✓ ImageGenerationService imported successfully")
    except Exception as e:
        pytest.fail(f"Failed to import ImageGenerationService: {e}")


def test_request_validation():
    """测试请求模型验证"""
    from schemas import ImageGenerationRequest
    
    # 测试有效请求
    valid_request = {
        "poetry_id": str(uuid.uuid4()),
        "generation_type": "teacher_teaching",
        "style": "ink_wash",
        "size": "1024x1024",
        "quality": "standard"
    }
    
    try:
        request = ImageGenerationRequest(**valid_request)
        assert request.poetry_id is not None
        assert request.generation_type == "teacher_teaching"
        print("✓ Request validation works correctly")
    except Exception as e:
        pytest.fail(f"Request validation failed: {e}")


def test_response_model():
    """测试响应模型"""
    from schemas import TaskCreationResponse
    
    response_data = {
        "task_id": uuid.uuid4(),
        "status": "pending",
        "message": "Task created successfully"
    }
    
    try:
        response = TaskCreationResponse(**response_data)
        assert response.status == "pending"
        assert response.message == "Task created successfully"
        print("✓ Response model works correctly")
    except Exception as e:
        pytest.fail(f"Response model failed: {e}")


@patch('image_generation_service.ImageGenerationService')
def test_router_endpoints_structure(mock_service):
    """测试路由端点结构"""
    from routers.poetry_images_router import router
    
    # 检查路由是否包含预期的端点
    routes = [route.path for route in router.routes]
    
    expected_endpoints = [
        "/generate",
        "/{image_id}",
        "/{image_id}/regenerate", 
        "/{image_id}/refine",
        "/{image_id}/inpaint",
        "/{image_id}/versions",
        "/{image_id}/share",
        "/batch-delete",
        "/tasks/{task_id}"
    ]
    
    for endpoint in expected_endpoints:
        # 检查是否有匹配的路由（考虑到路由可能有前缀）
        matching_routes = [route for route in routes if endpoint in route or route.endswith(endpoint)]
        assert len(matching_routes) > 0, f"Missing endpoint: {endpoint}"
    
    print("✓ All expected endpoints are present in router")


def test_enum_imports():
    """测试枚举类型导入"""
    try:
        from models import (
            ImageGenerationType,
            ImageStyle,
            ImageSize,
            ImageQuality,
            RegenerationMode,
            RefinementType,
            ServiceProvider
        )
        
        # 测试枚举值
        assert ImageGenerationType.TEACHER_TEACHING == "teacher_teaching"
        assert ImageStyle.INK_WASH == "ink_wash"
        assert ImageSize.SQUARE == "1024x1024"
        assert ImageQuality.STANDARD == "standard"
        assert RegenerationMode.FULL == "full"
        assert RefinementType.ADJUST_COLOR == "adjust_color"
        
        print("✓ All enums imported and values correct")
    except Exception as e:
        pytest.fail(f"Enum import failed: {e}")


if __name__ == "__main__":
    # 运行所有测试
    test_router_import()
    test_schemas_import()
    test_service_import()
    test_request_validation()
    test_response_model()
    test_router_endpoints_structure()
    test_enum_imports()
    
    print("\n🎉 All basic tests passed! Poetry images API is ready.")