"""
测试题目导入功能
"""
import pytest
from quiz_import_service import QuizImportService
from io import BytesIO


def test_generate_template():
    """测试生成Excel模板"""
    template = QuizImportService.generate_template()
    
    # 验证返回的是BytesIO对象
    assert isinstance(template, BytesIO)
    
    # 验证文件不为空
    content = template.read()
    assert len(content) > 0
    
    print("✓ 模板生成测试通过")


def test_validate_row_valid_choice():
    """测试验证有效的选择题"""
    import pandas as pd
    
    row = pd.Series({
        '题型': '选择题',
        '题目内容': '《静夜思》的作者是谁？',
        '选项A': '李白',
        '选项B': '杜甫',
        '选项C': '白居易',
        '选项D': '王维',
        '正确答案': 'A',
        '分值': 5,
        '难度': '简单',
        '解析': '李白是唐代著名诗人'
    })
    
    result = QuizImportService.validate_row(1, row)
    
    assert result['valid'] == True
    assert result['question']['question_type'] == 'choice'
    assert result['question']['content'] == '《静夜思》的作者是谁？'
    assert result['question']['options'] == {'A': '李白', 'B': '杜甫', 'C': '白居易', 'D': '王维'}
    assert result['question']['correct_answer'] == 'A'
    assert result['question']['score'] == 5
    assert result['question']['difficulty'] == 'easy'
    
    print("✓ 选择题验证测试通过")


def test_validate_row_valid_fill_blank():
    """测试验证有效的填空题"""
    import pandas as pd
    
    row = pd.Series({
        '题型': '填空题',
        '题目内容': '床前明月光，疑是____。',
        '选项A': '',
        '选项B': '',
        '选项C': '',
        '选项D': '',
        '正确答案': '地上霜',
        '分值': 5,
        '难度': '简单',
        '解析': '这是《静夜思》的第二句'
    })
    
    result = QuizImportService.validate_row(1, row)
    
    assert result['valid'] == True
    assert result['question']['question_type'] == 'fill_blank'
    assert result['question']['content'] == '床前明月光，疑是____。'
    assert result['question']['options'] is None
    assert result['question']['correct_answer'] == '地上霜'
    
    print("✓ 填空题验证测试通过")


def test_validate_row_invalid_missing_type():
    """测试验证缺少题型的情况"""
    import pandas as pd
    
    row = pd.Series({
        '题型': '',
        '题目内容': '测试题目',
        '选项A': '',
        '选项B': '',
        '选项C': '',
        '选项D': '',
        '正确答案': '答案',
        '分值': 5,
        '难度': '简单',
        '解析': ''
    })
    
    result = QuizImportService.validate_row(1, row)
    
    assert result['valid'] == False
    assert any(error['field'] == '题型' for error in result['errors'])
    
    print("✓ 缺少题型验证测试通过")


def test_validate_row_invalid_choice_missing_options():
    """测试验证选择题缺少选项的情况"""
    import pandas as pd
    
    row = pd.Series({
        '题型': '选择题',
        '题目内容': '测试题目',
        '选项A': '选项A',
        '选项B': '',
        '选项C': '',
        '选项D': '',
        '正确答案': 'A',
        '分值': 5,
        '难度': '简单',
        '解析': ''
    })
    
    result = QuizImportService.validate_row(1, row)
    
    assert result['valid'] == False
    assert any(error['field'] == '选项' for error in result['errors'])
    
    print("✓ 选择题缺少选项验证测试通过")


def test_validate_row_invalid_score():
    """测试验证无效分值的情况"""
    import pandas as pd
    
    row = pd.Series({
        '题型': '填空题',
        '题目内容': '测试题目',
        '选项A': '',
        '选项B': '',
        '选项C': '',
        '选项D': '',
        '正确答案': '答案',
        '分值': 'abc',  # 无效分值
        '难度': '简单',
        '解析': ''
    })
    
    result = QuizImportService.validate_row(1, row)
    
    assert result['valid'] == False
    assert any(error['field'] == '分值' for error in result['errors'])
    
    print("✓ 无效分值验证测试通过")


if __name__ == "__main__":
    print("开始测试题目导入功能...\n")
    
    try:
        test_generate_template()
        test_validate_row_valid_choice()
        test_validate_row_valid_fill_blank()
        test_validate_row_invalid_missing_type()
        test_validate_row_invalid_choice_missing_options()
        test_validate_row_invalid_score()
        
        print("\n✅ 所有测试通过！")
    except AssertionError as e:
        print(f"\n❌ 测试失败: {e}")
    except Exception as e:
        print(f"\n❌ 测试出错: {e}")
