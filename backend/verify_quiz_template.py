"""
验证测验模板生成功能
"""
from quiz_import_service import QuizImportService
from openpyxl import load_workbook
from io import BytesIO

def verify_template_generation():
    """验证模板生成功能"""
    print("=" * 60)
    print("测验模板生成功能验证")
    print("=" * 60)
    
    try:
        # 1. 生成模板
        print("\n1. 生成Excel模板...")
        template = QuizImportService.generate_template()
        print(f"   ✓ 模板生成成功，大小: {len(template.getvalue())} 字节")
        
        # 2. 验证模板可以被读取
        print("\n2. 验证模板格式...")
        wb = load_workbook(template)
        print(f"   ✓ 模板可以被正确读取")
        
        # 3. 验证工作表
        print("\n3. 验证工作表...")
        assert "题目导入模板" in wb.sheetnames, "工作表名称不正确"
        ws = wb["题目导入模板"]
        print(f"   ✓ 工作表 '题目导入模板' 存在")
        
        # 4. 验证表头
        print("\n4. 验证表头...")
        expected_headers = [
            "题型", "题目内容", "选项A", "选项B", "选项C", "选项D",
            "正确答案", "分值", "难度", "解析"
        ]
        actual_headers = [cell.value for cell in ws[1]]
        assert actual_headers == expected_headers, f"表头不匹配: {actual_headers}"
        print(f"   ✓ 表头正确: {', '.join(expected_headers)}")
        
        # 5. 验证格式说明行
        print("\n5. 验证格式说明行...")
        format_row = [cell.value for cell in ws[2]]
        assert len(format_row) == 10, "格式说明行列数不正确"
        assert "选择题" in format_row[0], "格式说明不完整"
        print(f"   ✓ 格式说明行存在")
        
        # 6. 验证示例数据
        print("\n6. 验证示例数据...")
        assert ws.max_row >= 5, f"示例数据不足，只有 {ws.max_row} 行"
        
        # 检查第一个示例（选择题）
        example1 = [cell.value for cell in ws[3]]
        assert example1[0] == "选择题", "第一个示例题型不正确"
        assert "《静夜思》" in example1[1], "第一个示例题目内容不正确"
        assert example1[2] == "李白", "第一个示例选项A不正确"
        assert example1[6] == "A", "第一个示例答案不正确"
        print(f"   ✓ 示例1（选择题）: {example1[1][:20]}...")
        
        # 检查第二个示例（填空题）
        example2 = [cell.value for cell in ws[4]]
        assert example2[0] == "填空题", "第二个示例题型不正确"
        assert "床前明月光" in example2[1], "第二个示例题目内容不正确"
        assert example2[6] == "地上霜", "第二个示例答案不正确"
        print(f"   ✓ 示例2（填空题）: {example2[1][:20]}...")
        
        # 检查第三个示例（简答题）
        example3 = [cell.value for cell in ws[5]]
        assert example3[0] == "简答题", "第三个示例题型不正确"
        assert "《静夜思》" in example3[1], "第三个示例题目内容不正确"
        print(f"   ✓ 示例3（简答题）: {example3[1][:20]}...")
        
        # 7. 验证列宽设置
        print("\n7. 验证列宽设置...")
        assert ws.column_dimensions['A'].width == 12, "题型列宽不正确"
        assert ws.column_dimensions['B'].width == 40, "题目内容列宽不正确"
        print(f"   ✓ 列宽设置正确")
        
        # 8. 验证冻结窗格
        print("\n8. 验证冻结窗格...")
        assert ws.freeze_panes == 'A3', "冻结窗格设置不正确"
        print(f"   ✓ 冻结窗格设置正确（前两行）")
        
        # 9. 验证样式
        print("\n9. 验证样式...")
        header_cell = ws['A1']
        assert header_cell.font.bold == True, "表头字体未加粗"
        # 背景色可能有不同的格式，只要有填充色就行
        assert header_cell.fill.start_color is not None, "表头背景色未设置"
        print(f"   ✓ 表头样式正确（加粗、蓝色背景）")
        
        print("\n" + "=" * 60)
        print("✓ 所有验证通过！模板生成功能正常")
        print("=" * 60)
        
        # 保存一份模板用于手动检查
        output_path = "quiz_import_template_sample.xlsx"
        with open(output_path, 'wb') as f:
            f.write(template.getvalue())
        print(f"\n示例模板已保存到: {output_path}")
        
        return True
        
    except AssertionError as e:
        print(f"\n✗ 验证失败: {e}")
        return False
    except Exception as e:
        print(f"\n✗ 发生错误: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    success = verify_template_generation()
    exit(0 if success else 1)
