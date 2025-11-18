"""
测试 AI 响应解析功能
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from syllabus_tasks import parse_ai_poetry_response

# 测试用例1: 正常的 JSON 响应
test_case_1 = """
```json
[
  {
    "title": "静夜思",
    "author": "李白",
    "dynasty": "唐",
    "content": "床前明月光，疑是地上霜。\\n举头望明月，低头思故乡。",
    "grade_level": "primary",
    "textbook_version": "部编人教版"
  }
]
```
"""

# 测试用例2: 包含 null 值的响应
test_case_2 = """
```json
[
  {
    "title": "春晓",
    "author": null,
    "dynasty": null,
    "content": "春眠不觉晓，处处闻啼鸟。\\n夜来风雨声，花落知多少。",
    "grade_level": null,
    "textbook_version": null
  }
]
```
"""

# 测试用例3: 没有 JSON 标记的响应
test_case_3 = """
[
  {
    "title": "登鹳雀楼",
    "author": "王之涣",
    "dynasty": "唐",
    "content": "白日依山尽，黄河入海流。\\n欲穷千里目，更上一层楼。"
  }
]
"""

# 测试用例4: 空数组
test_case_4 = "[]"

# 测试用例5: AI 添加了说明文字
test_case_5 = """
好的，我已经从文档中提取了诗词信息：

```json
[
  {
    "title": "望庐山瀑布",
    "author": "李白",
    "dynasty": "唐",
    "content": "日照香炉生紫烟，遥看瀑布挂前川。\\n飞流直下三千尺，疑是银河落九天。"
  }
]
```

以上是提取的结果。
"""

def test_parse(test_name, test_data):
    """测试解析函数"""
    print(f"\n{'='*60}")
    print(f"测试: {test_name}")
    print(f"{'='*60}")
    
    try:
        result = parse_ai_poetry_response(test_data)
        print(f"✅ 解析成功！")
        print(f"提取到 {len(result)} 首诗词：")
        for i, poetry in enumerate(result, 1):
            print(f"\n诗词 {i}:")
            print(f"  标题: {poetry['title']}")
            print(f"  作者: {poetry['author']}")
            print(f"  朝代: {poetry['dynasty']}")
            print(f"  内容: {poetry['content'][:50]}...")
            print(f"  学段: {poetry['grade_level']}")
            print(f"  教材版本: {poetry['textbook_version']}")
        return True
    except Exception as e:
        print(f"❌ 解析失败: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    print("开始测试 AI 响应解析功能")
    print("="*60)
    
    results = []
    
    results.append(test_parse("测试用例1: 正常的 JSON 响应", test_case_1))
    results.append(test_parse("测试用例2: 包含 null 值的响应", test_case_2))
    results.append(test_parse("测试用例3: 没有 JSON 标记的响应", test_case_3))
    results.append(test_parse("测试用例4: 空数组", test_case_4))
    results.append(test_parse("测试用例5: AI 添加了说明文字", test_case_5))
    
    print(f"\n{'='*60}")
    print(f"测试总结")
    print(f"{'='*60}")
    print(f"总共测试: {len(results)} 个用例")
    print(f"成功: {sum(results)} 个")
    print(f"失败: {len(results) - sum(results)} 个")
    
    if all(results):
        print("\n✅ 所有测试通过！")
    else:
        print("\n❌ 部分测试失败")
