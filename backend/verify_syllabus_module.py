"""
验证教学大纲管理模块
"""
import sys
import os

# 添加当前目录到Python路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def test_document_parsers():
    """测试文档解析器"""
    print("=" * 60)
    print("测试文档解析器")
    print("=" * 60)
    
    try:
        from document_parsers import (
            DocumentParserFactory,
            DOCXParser,
            PDFParser,
            MarkdownParser,
            TXTParser
        )
        print("✓ 文档解析器模块导入成功")
        
        # 测试工厂类
        factory = DocumentParserFactory()
        print("✓ 文档解析器工厂创建成功")
        
        # 测试各个解析器
        parsers = [
            (DOCXParser(), '.docx'),
            (PDFParser(), '.pdf'),
            (MarkdownParser(), '.md'),
            (TXTParser(), '.txt')
        ]
        
        for parser, ext in parsers:
            assert parser.supports(ext), f"{parser.__class__.__name__} should support {ext}"
            print(f"✓ {parser.__class__.__name__} 支持 {ext} 格式")
        
        # 测试工厂获取解析器
        test_files = {
            'test.docx': DOCXParser,
            'test.pdf': PDFParser,
            'test.md': MarkdownParser,
            'test.txt': TXTParser
        }
        
        for filename, expected_class in test_files.items():
            parser = factory.get_parser(filename)
            assert parser is not None, f"Should get parser for {filename}"
            assert isinstance(parser, expected_class), f"Wrong parser type for {filename}"
            print(f"✓ 工厂正确返回 {filename} 的解析器")
        
        print("\n✅ 文档解析器测试通过\n")
        return True
        
    except Exception as e:
        print(f"\n❌ 文档解析器测试失败: {e}\n")
        import traceback
        traceback.print_exc()
        return False


def test_syllabus_router():
    """测试大纲路由"""
    print("=" * 60)
    print("测试大纲路由")
    print("=" * 60)
    
    try:
        from routers import syllabus_router
        print("✓ 大纲路由模块导入成功")
        
        # 检查路由器
        assert hasattr(syllabus_router, 'router'), "应该有router对象"
        print("✓ 路由器对象存在")
        
        # 检查关键函数
        functions = [
            'upload_syllabus',
            'get_syllabi',
            'get_syllabus_detail',
            'delete_syllabus'
        ]
        
        for func_name in functions:
            assert hasattr(syllabus_router, func_name), f"应该有{func_name}函数"
            print(f"✓ {func_name} 函数存在")
        
        print("\n✅ 大纲路由测试通过\n")
        return True
        
    except Exception as e:
        print(f"\n❌ 大纲路由测试失败: {e}\n")
        import traceback
        traceback.print_exc()
        return False


def test_syllabus_tasks():
    """测试大纲分析任务"""
    print("=" * 60)
    print("测试大纲分析任务")
    print("=" * 60)
    
    try:
        from syllabus_tasks import (
            analyze_syllabus,
            extract_poetry_with_ai,
            build_poetry_extraction_prompt,
            parse_ai_poetry_response,
            save_poetry_to_database
        )
        print("✓ 大纲任务模块导入成功")
        
        # 测试提示词构建
        test_content = "这是一个测试文档，包含《静夜思》李白的诗。"
        prompt = build_poetry_extraction_prompt(test_content)
        assert len(prompt) > 0, "提示词不应为空"
        assert "JSON" in prompt, "提示词应包含JSON格式说明"
        print("✓ 提示词构建函数正常")
        
        # 测试AI响应解析
        test_response = '''```json
[
  {
    "title": "静夜思",
    "author": "李白",
    "dynasty": "唐",
    "content": "床前明月光，疑是地上霜。\\n举头望明月，低头思故乡。",
    "grade_level": "primary",
    "textbook_version": "人教版"
  }
]
```'''
        
        poetry_list = parse_ai_poetry_response(test_response)
        assert len(poetry_list) == 1, "应该解析出1首诗"
        assert poetry_list[0]['title'] == "静夜思", "诗词标题应该正确"
        assert poetry_list[0]['author'] == "李白", "作者应该正确"
        print("✓ AI响应解析函数正常")
        
        # 测试空响应
        empty_response = "[]"
        empty_list = parse_ai_poetry_response(empty_response)
        assert len(empty_list) == 0, "空响应应该返回空列表"
        print("✓ 空响应处理正常")
        
        print("\n✅ 大纲任务测试通过\n")
        return True
        
    except Exception as e:
        print(f"\n❌ 大纲任务测试失败: {e}\n")
        import traceback
        traceback.print_exc()
        return False


def test_schemas():
    """测试数据模式"""
    print("=" * 60)
    print("测试数据模式")
    print("=" * 60)
    
    try:
        from schemas import SyllabusResponse, SyllabusDetailResponse
        print("✓ 大纲相关模式导入成功")
        
        # 检查字段
        assert hasattr(SyllabusResponse, 'model_fields'), "应该有model_fields"
        print("✓ SyllabusResponse 模式定义正确")
        
        assert hasattr(SyllabusDetailResponse, 'model_fields'), "应该有model_fields"
        print("✓ SyllabusDetailResponse 模式定义正确")
        
        print("\n✅ 数据模式测试通过\n")
        return True
        
    except Exception as e:
        print(f"\n❌ 数据模式测试失败: {e}\n")
        import traceback
        traceback.print_exc()
        return False


def test_models():
    """测试数据模型"""
    print("=" * 60)
    print("测试数据模型")
    print("=" * 60)
    
    try:
        from models import Syllabus, Poetry, TaskStatus
        print("✓ 数据模型导入成功")
        
        # 检查Syllabus模型
        assert hasattr(Syllabus, '__tablename__'), "Syllabus应该有表名"
        assert Syllabus.__tablename__ == 'syllabi', "表名应该是syllabi"
        print("✓ Syllabus 模型定义正确")
        
        # 检查Poetry模型
        assert hasattr(Poetry, '__tablename__'), "Poetry应该有表名"
        assert Poetry.__tablename__ == 'poetry', "表名应该是poetry"
        print("✓ Poetry 模型定义正确")
        
        # 检查TaskStatus枚举
        assert hasattr(TaskStatus, 'PENDING'), "应该有PENDING状态"
        assert hasattr(TaskStatus, 'PROCESSING'), "应该有PROCESSING状态"
        assert hasattr(TaskStatus, 'COMPLETED'), "应该有COMPLETED状态"
        assert hasattr(TaskStatus, 'FAILED'), "应该有FAILED状态"
        print("✓ TaskStatus 枚举定义正确")
        
        print("\n✅ 数据模型测试通过\n")
        return True
        
    except Exception as e:
        print(f"\n❌ 数据模型测试失败: {e}\n")
        import traceback
        traceback.print_exc()
        return False


def main():
    """运行所有测试"""
    print("\n" + "=" * 60)
    print("教学大纲管理模块验证")
    print("=" * 60 + "\n")
    
    results = []
    
    # 运行各项测试
    results.append(("数据模型", test_models()))
    results.append(("数据模式", test_schemas()))
    results.append(("文档解析器", test_document_parsers()))
    results.append(("大纲路由", test_syllabus_router()))
    results.append(("大纲任务", test_syllabus_tasks()))
    
    # 汇总结果
    print("=" * 60)
    print("测试结果汇总")
    print("=" * 60)
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for name, result in results:
        status = "✅ 通过" if result else "❌ 失败"
        print(f"{name}: {status}")
    
    print(f"\n总计: {passed}/{total} 测试通过")
    
    if passed == total:
        print("\n🎉 所有测试通过！教学大纲管理模块实现正确。\n")
        return 0
    else:
        print(f"\n⚠️  有 {total - passed} 个测试失败，请检查实现。\n")
        return 1


if __name__ == "__main__":
    sys.exit(main())
