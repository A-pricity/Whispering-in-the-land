"""
测试大纲文档解析和诗词提取功能
用于调试和验证
"""
import sys
import logging
from pathlib import Path

# 设置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# 导入必要的模块
from document_parsers import parse_document
from syllabus_tasks import build_poetry_extraction_prompt, parse_ai_poetry_response

def test_document_parsing(file_path: str):
    """测试文档解析"""
    print("\n" + "="*80)
    print("步骤 1: 测试文档解析")
    print("="*80)
    
    try:
        content = parse_document(file_path)
        print(f"✓ 文档解析成功")
        print(f"  文档长度: {len(content)} 字符")
        print(f"\n  文档内容预览 (前800字符):")
        print("-" * 80)
        print(content[:800])
        print("-" * 80)
        
        if len(content.strip()) < 10:
            print("✗ 警告: 文档内容太短或为空")
            return None
            
        return content
    except Exception as e:
        print(f"✗ 文档解析失败: {e}")
        import traceback
        traceback.print_exc()
        return None

def test_prompt_building(content: str):
    """测试提示词构建"""
    print("\n" + "="*80)
    print("步骤 2: 测试提示词构建")
    print("="*80)
    
    try:
        prompt = build_poetry_extraction_prompt(content)
        print(f"✓ 提示词构建成功")
        print(f"  提示词长度: {len(prompt)} 字符")
        print(f"\n  提示词预览 (前1000字符):")
        print("-" * 80)
        print(prompt[:1000])
        print("-" * 80)
        return prompt
    except Exception as e:
        print(f"✗ 提示词构建失败: {e}")
        import traceback
        traceback.print_exc()
        return None

def test_ai_response_parsing(sample_response: str):
    """测试 AI 响应解析"""
    print("\n" + "="*80)
    print("步骤 3: 测试 AI 响应解析")
    print("="*80)
    
    try:
        poetry_list = parse_ai_poetry_response(sample_response)
        print(f"✓ AI 响应解析成功")
        print(f"  提取到 {len(poetry_list)} 首诗词")
        
        for idx, poetry in enumerate(poetry_list, 1):
            print(f"\n  诗词 {idx}:")
            print(f"    标题: {poetry['title']}")
            print(f"    作者: {poetry['author']}")
            print(f"    朝代: {poetry['dynasty']}")
            print(f"    内容长度: {len(poetry['content'])} 字符")
            print(f"    学段: {poetry['grade_level']}")
            print(f"    教材版本: {poetry['textbook_version']}")
        
        return poetry_list
    except Exception as e:
        print(f"✗ AI 响应解析失败: {e}")
        import traceback
        traceback.print_exc()
        return None

def main():
    """主函数"""
    print("\n" + "="*80)
    print("大纲文档解析和诗词提取测试工具")
    print("="*80)
    
    # 检查命令行参数
    if len(sys.argv) < 2:
        print("\n使用方法:")
        print("  python test_syllabus_extraction.py <文档路径>")
        print("\n示例:")
        print("  python test_syllabus_extraction.py ../uploads/syllabus.docx")
        print("  python test_syllabus_extraction.py ../uploads/syllabus.pdf")
        return
    
    file_path = sys.argv[1]
    
    # 检查文件是否存在
    if not Path(file_path).exists():
        print(f"\n✗ 错误: 文件不存在: {file_path}")
        return
    
    print(f"\n测试文件: {file_path}")
    
    # 步骤 1: 测试文档解析
    content = test_document_parsing(file_path)
    if not content:
        print("\n✗ 测试失败: 无法解析文档")
        return
    
    # 步骤 2: 测试提示词构建
    prompt = test_prompt_building(content)
    if not prompt:
        print("\n✗ 测试失败: 无法构建提示词")
        return
    
    # 步骤 3: 测试 AI 响应解析（使用示例响应）
    print("\n" + "="*80)
    print("提示: 如果要测试 AI 响应解析，请提供 AI 返回的 JSON 响应")
    print("="*80)
    
    sample_response = """```json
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
```"""
    
    print("\n使用示例 AI 响应进行测试:")
    test_ai_response_parsing(sample_response)
    
    print("\n" + "="*80)
    print("测试完成")
    print("="*80)
    print("\n下一步:")
    print("1. 如果文档解析成功，说明文档格式正确")
    print("2. 将上面的提示词复制到 AI 服务中测试，查看 AI 返回的内容")
    print("3. 如果 AI 返回了内容，将其保存到文件中，然后运行:")
    print("   python test_syllabus_extraction.py <文档路径> <AI响应文件>")

if __name__ == "__main__":
    main()
