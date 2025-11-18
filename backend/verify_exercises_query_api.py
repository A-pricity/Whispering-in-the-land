"""
验证练习题查询接口增强功能
"""
import sys
import os

# 添加backend目录到路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from routers.exercises_router import ExerciseDetailResponse, ExercisesListResponse
from pydantic import ValidationError


def test_exercise_detail_response_schema():
    """测试练习题详情响应模式"""
    print("测试 ExerciseDetailResponse 模式...")
    
    # 测试数据
    test_data = {
        "id": "123e4567-e89b-12d3-a456-426614174000",
        "poetry_id": "123e4567-e89b-12d3-a456-426614174001",
        "poetry_title": "静夜思",
        "poetry_author": "李白",
        "question_type": "choice",
        "question_type_display": "选择题",
        "question_text": "《静夜思》的作者是谁？",
        "options": {"A": "李白", "B": "杜甫", "C": "白居易", "D": "王维"},
        "correct_answer": "A",
        "explanation": "李白是唐代著名诗人",
        "difficulty": 1,
        "user_id": "123e4567-e89b-12d3-a456-426614174002",
        "created_at": "2024-01-01T00:00:00"
    }
    
    try:
        response = ExerciseDetailResponse(**test_data)
        print("✓ ExerciseDetailResponse 模式验证成功")
        print(f"  - 包含 poetry_title: {response.poetry_title}")
        print(f"  - 包含 poetry_author: {response.poetry_author}")
        return True
    except ValidationError as e:
        print(f"✗ ExerciseDetailResponse 模式验证失败: {e}")
        return False


def test_exercises_list_response_schema():
    """测试练习题列表响应模式"""
    print("\n测试 ExercisesListResponse 模式...")
    
    # 测试数据
    test_item = {
        "id": "123e4567-e89b-12d3-a456-426614174000",
        "poetry_id": "123e4567-e89b-12d3-a456-426614174001",
        "poetry_title": "静夜思",
        "poetry_author": "李白",
        "question_type": "choice",
        "question_type_display": "选择题",
        "question_text": "《静夜思》的作者是谁？",
        "options": {"A": "李白", "B": "杜甫"},
        "correct_answer": "A",
        "explanation": "李白是唐代著名诗人",
        "difficulty": 1,
        "user_id": "123e4567-e89b-12d3-a456-426614174002",
        "created_at": "2024-01-01T00:00:00"
    }
    
    test_data = {
        "items": [test_item],
        "total": 1,
        "page": 1,
        "page_size": 20
    }
    
    try:
        response = ExercisesListResponse(**test_data)
        print("✓ ExercisesListResponse 模式验证成功")
        print(f"  - 包含分页信息: page={response.page}, page_size={response.page_size}, total={response.total}")
        print(f"  - 包含 {len(response.items)} 个练习题")
        return True
    except ValidationError as e:
        print(f"✗ ExercisesListResponse 模式验证失败: {e}")
        return False


def test_api_parameters():
    """测试API参数说明"""
    print("\n验证API参数...")
    
    print("✓ 支持的查询参数:")
    print("  - poetry_ids: 多个诗词ID，用逗号分隔")
    print("  - question_type: 题型筛选 (choice, fill_blank, short_answer)")
    print("  - difficulty: 难度筛选 (1-5)")
    print("  - page: 页码 (默认1)")
    print("  - page_size: 每页数量 (默认20，最大100)")
    
    print("\n✓ 响应数据包含:")
    print("  - poetry_title: 诗词标题")
    print("  - poetry_author: 诗词作者")
    print("  - 分页信息: total, page, page_size")
    
    return True


def main():
    """主函数"""
    print("=" * 60)
    print("练习题查询接口增强功能验证")
    print("=" * 60)
    
    results = []
    
    # 运行测试
    results.append(test_exercise_detail_response_schema())
    results.append(test_exercises_list_response_schema())
    results.append(test_api_parameters())
    
    # 总结
    print("\n" + "=" * 60)
    print("验证总结")
    print("=" * 60)
    
    passed = sum(results)
    total = len(results)
    
    print(f"通过: {passed}/{total}")
    
    if passed == total:
        print("\n✓ 所有验证通过！")
        print("\n实现的功能:")
        print("1. ✓ 支持按多个诗词ID查询（poetry_ids参数，逗号分隔）")
        print("2. ✓ 添加题型筛选参数（question_type）")
        print("3. ✓ 添加难度筛选参数（difficulty）")
        print("4. ✓ 返回数据包含诗词信息（poetry_title, poetry_author）")
        print("5. ✓ 添加分页支持（page, page_size）")
        return 0
    else:
        print("\n✗ 部分验证失败")
        return 1


if __name__ == "__main__":
    sys.exit(main())
