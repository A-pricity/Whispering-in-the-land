"""
将测试文件转换为 PDF 和 DOCX 格式
需要安装：pip install markdown2 python-docx reportlab
"""
import os
from pathlib import Path

def convert_to_docx():
    """转换为 Word 文档"""
    try:
        from docx import Document
        from docx.shared import Pt, Inches
        from docx.enum.text import WD_ALIGN_PARAGRAPH
        
        files = [
            'correct_syllabus_primary.md',
            'correct_syllabus_middle.txt',
            'wrong_syllabus_algorithm.md',
            'wrong_syllabus_math.txt'
        ]
        
        for filename in files:
            if not os.path.exists(filename):
                print(f"⚠️  文件不存在: {filename}")
                continue
            
            # 读取文件内容
            with open(filename, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # 创建 Word 文档
            doc = Document()
            
            # 设置默认字体
            style = doc.styles['Normal']
            style.font.name = '宋体'
            style.font.size = Pt(12)
            
            # 按行处理内容
            lines = content.split('\n')
            for line in lines:
                line = line.strip()
                
                if not line:
                    # 空行
                    doc.add_paragraph()
                elif line.startswith('# '):
                    # 一级标题
                    p = doc.add_heading(line[2:], level=1)
                elif line.startswith('## '):
                    # 二级标题
                    p = doc.add_heading(line[3:], level=2)
                elif line.startswith('### '):
                    # 三级标题
                    p = doc.add_heading(line[4:], level=3)
                elif line.startswith('#### '):
                    # 四级标题
                    p = doc.add_heading(line[5:], level=4)
                elif line.startswith('```'):
                    # 代码块标记，跳过
                    continue
                elif line.startswith('---') or line.startswith('==='):
                    # 分隔线
                    doc.add_paragraph('_' * 50)
                else:
                    # 普通段落
                    doc.add_paragraph(line)
            
            # 保存文档
            output_filename = filename.rsplit('.', 1)[0] + '.docx'
            doc.save(output_filename)
            print(f"✅ 已生成: {output_filename}")
        
        print("\n✅ Word 文档转换完成！")
        return True
        
    except ImportError:
        print("❌ 缺少 python-docx 库")
        print("请运行: pip install python-docx")
        return False
    except Exception as e:
        print(f"❌ 转换失败: {e}")
        return False


def convert_to_pdf():
    """转换为 PDF 文档"""
    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.units import inch
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak
        from reportlab.pdfbase import pdfmetrics
        from reportlab.pdfbase.ttfonts import TTFont
        
        # 注册中文字体（需要系统中有这些字体）
        try:
            pdfmetrics.registerFont(TTFont('SimSun', 'simsun.ttc'))
            font_name = 'SimSun'
        except:
            try:
                pdfmetrics.registerFont(TTFont('SimSun', 'C:/Windows/Fonts/simsun.ttc'))
                font_name = 'SimSun'
            except:
                print("⚠️  未找到中文字体，PDF 可能无法正确显示中文")
                font_name = 'Helvetica'
        
        files = [
            'correct_syllabus_primary.md',
            'correct_syllabus_middle.txt',
            'wrong_syllabus_algorithm.md',
            'wrong_syllabus_math.txt'
        ]
        
        for filename in files:
            if not os.path.exists(filename):
                print(f"⚠️  文件不存在: {filename}")
                continue
            
            # 读取文件内容
            with open(filename, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # 创建 PDF
            output_filename = filename.rsplit('.', 1)[0] + '.pdf'
            doc = SimpleDocTemplate(output_filename, pagesize=A4)
            
            # 样式
            styles = getSampleStyleSheet()
            styles.add(ParagraphStyle(
                name='ChineseTitle',
                fontName=font_name,
                fontSize=18,
                leading=22,
                spaceAfter=12
            ))
            styles.add(ParagraphStyle(
                name='ChineseHeading',
                fontName=font_name,
                fontSize=14,
                leading=18,
                spaceAfter=10
            ))
            styles.add(ParagraphStyle(
                name='ChineseBody',
                fontName=font_name,
                fontSize=11,
                leading=14,
                spaceAfter=6
            ))
            
            # 构建内容
            story = []
            lines = content.split('\n')
            
            for line in lines:
                line = line.strip()
                
                if not line:
                    story.append(Spacer(1, 0.2*inch))
                elif line.startswith('# '):
                    story.append(Paragraph(line[2:], styles['ChineseTitle']))
                elif line.startswith('## '):
                    story.append(Paragraph(line[3:], styles['ChineseHeading']))
                elif line.startswith('### ') or line.startswith('#### '):
                    story.append(Paragraph(line.lstrip('#').strip(), styles['ChineseHeading']))
                elif line.startswith('```'):
                    continue
                elif line.startswith('---') or line.startswith('==='):
                    story.append(Spacer(1, 0.1*inch))
                else:
                    try:
                        story.append(Paragraph(line, styles['ChineseBody']))
                    except:
                        # 如果有特殊字符导致错误，跳过
                        pass
            
            # 生成 PDF
            doc.build(story)
            print(f"✅ 已生成: {output_filename}")
        
        print("\n✅ PDF 文档转换完成！")
        return True
        
    except ImportError:
        print("❌ 缺少 reportlab 库")
        print("请运行: pip install reportlab")
        return False
    except Exception as e:
        print(f"❌ 转换失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    print("="*60)
    print("测试文件格式转换工具")
    print("="*60)
    print()
    
    # 检查文件是否存在
    files = [
        'correct_syllabus_primary.md',
        'correct_syllabus_middle.txt',
        'wrong_syllabus_algorithm.md',
        'wrong_syllabus_math.txt'
    ]
    
    missing_files = [f for f in files if not os.path.exists(f)]
    if missing_files:
        print("⚠️  以下文件不存在:")
        for f in missing_files:
            print(f"   - {f}")
        print()
    
    print("开始转换...")
    print()
    
    # 转换为 DOCX
    print("1. 转换为 Word 文档 (.docx)")
    print("-" * 60)
    docx_success = convert_to_docx()
    print()
    
    # 转换为 PDF
    print("2. 转换为 PDF 文档 (.pdf)")
    print("-" * 60)
    pdf_success = convert_to_pdf()
    print()
    
    # 总结
    print("="*60)
    print("转换完成！")
    print("="*60)
    
    if docx_success:
        print("✅ Word 文档已生成")
    else:
        print("❌ Word 文档生成失败")
    
    if pdf_success:
        print("✅ PDF 文档已生成")
    else:
        print("❌ PDF 文档生成失败")
    
    print()
    print("生成的文件:")
    for f in files:
        base = f.rsplit('.', 1)[0]
        if docx_success:
            print(f"  - {base}.docx")
        if pdf_success:
            print(f"  - {base}.pdf")


if __name__ == '__main__':
    main()
