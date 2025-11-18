"""
测验题目批量导入服务
提供Excel模板生成、文件解析、数据验证和错误报告功能
"""
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
import pandas as pd
from typing import Dict, List, Optional, Tuple
from io import BytesIO
import logging

logger = logging.getLogger(__name__)


class QuizImportService:
    """测验题目导入服务"""
    
    # 题型映射
    QUESTION_TYPES = {
        "选择题": "choice",
        "填空题": "fill_blank",
        "简答题": "short_answer"
    }
    
    # 难度映射
    DIFFICULTIES = {
        "简单": "easy",
        "中等": "medium",
        "困难": "hard"
    }
    
    # Excel列定义
    COLUMNS = [
        "题型", "题目内容", "选项A", "选项B", "选项C", "选项D",
        "正确答案", "分值", "难度", "解析"
    ]
    
    @classmethod
    def generate_template(cls) -> BytesIO:
        """
        生成Excel导入模板
        
        Returns:
            BytesIO: Excel文件的字节流
        """
        wb = Workbook()
        ws = wb.active
        ws.title = "题目导入模板"
        
        # 设置列宽
        column_widths = {
            'A': 12,  # 题型
            'B': 40,  # 题目内容
            'C': 15,  # 选项A
            'D': 15,  # 选项B
            'E': 15,  # 选项C
            'F': 15,  # 选项D
            'G': 20,  # 正确答案
            'H': 8,   # 分值
            'I': 12,  # 难度
            'J': 30   # 解析
        }
        
        for col, width in column_widths.items():
            ws.column_dimensions[col].width = width
        
        # 定义样式
        header_font = Font(bold=True, color="FFFFFF", size=11)
        header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
        header_alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        
        format_font = Font(size=9, italic=True)
        format_fill = PatternFill(start_color="E7E6E6", end_color="E7E6E6", fill_type="solid")
        format_alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)
        
        border = Border(
            left=Side(style='thin'),
            right=Side(style='thin'),
            top=Side(style='thin'),
            bottom=Side(style='thin')
        )
        
        # 第一行：表头
        ws.append(cls.COLUMNS)
        for cell in ws[1]:
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = header_alignment
            cell.border = border
        
        # 设置表头行高
        ws.row_dimensions[1].height = 30
        
        # 第二行：格式说明
        format_row = [
            "填写：选择题、填空题、简答题",
            "题目的完整描述",
            "第一个选项（选择题必填）",
            "第二个选项（选择题必填）",
            "第三个选项（选择题可选）",
            "第四个选项（选择题可选）",
            "选择题填A/B/C/D，其他填答案文本",
            "数字，如5",
            "简单/中等/困难（可选，默认中等）",
            "答案解析（可选）"
        ]
        ws.append(format_row)
        for cell in ws[2]:
            cell.font = format_font
            cell.fill = format_fill
            cell.alignment = format_alignment
            cell.border = border
        
        # 设置格式说明行高
        ws.row_dimensions[2].height = 40
        
        # 示例题目
        examples = [
            [
                "选择题",
                "《静夜思》的作者是谁？",
                "李白",
                "杜甫",
                "白居易",
                "王维",
                "A",
                "5",
                "简单",
                "李白是唐代著名诗人，《静夜思》是其代表作之一"
            ],
            [
                "填空题",
                "床前明月光，疑是____。",
                "",
                "",
                "",
                "",
                "地上霜",
                "5",
                "简单",
                "这是《静夜思》的第二句"
            ],
            [
                "简答题",
                "请简述《静夜思》表达的思想感情。",
                "",
                "",
                "",
                "",
                "表达了诗人在寂静的夜晚思念家乡的情感",
                "10",
                "中等",
                "可以从诗歌意境、用词等方面分析"
            ]
        ]
        
        for example in examples:
            ws.append(example)
        
        # 为示例行设置样式
        for row_idx in range(3, 6):
            for cell in ws[row_idx]:
                cell.border = border
                cell.alignment = Alignment(vertical="center", wrap_text=True)
            ws.row_dimensions[row_idx].height = 30
        
        # 冻结前两行
        ws.freeze_panes = 'A3'
        
        # 保存到BytesIO
        output = BytesIO()
        wb.save(output)
        output.seek(0)
        
        logger.info("Generated quiz import template")
        return output
    
    @classmethod
    def parse_file(cls, file_content: bytes, filename: str) -> Dict:
        """
        解析上传的文件
        
        Args:
            file_content: 文件内容（字节）
            filename: 文件名
            
        Returns:
            Dict: 包含解析结果的字典
                {
                    'success': int,  # 成功数量
                    'failed': int,   # 失败数量
                    'questions': List[Dict],  # 成功解析的题目
                    'errors': List[Dict]  # 错误列表
                }
        """
        try:
            # 根据文件扩展名选择解析方法
            if filename.endswith('.xlsx') or filename.endswith('.xls'):
                return cls._parse_excel(file_content)
            elif filename.endswith('.csv'):
                return cls._parse_csv(file_content)
            else:
                return {
                    'success': 0,
                    'failed': 1,
                    'questions': [],
                    'errors': [{
                        'row': 0,
                        'field': 'file',
                        'message': '不支持的文件格式，请上传.xlsx或.csv文件'
                    }]
                }
        except Exception as e:
            logger.error(f"Error parsing file: {e}", exc_info=True)
            return {
                'success': 0,
                'failed': 1,
                'questions': [],
                'errors': [{
                    'row': 0,
                    'field': 'file',
                    'message': f'文件解析失败: {str(e)}'
                }]
            }
    
    @classmethod
    def _parse_excel(cls, file_content: bytes) -> Dict:
        """解析Excel文件（优化版）"""
        try:
            # 使用pandas读取Excel，跳过格式说明行
            # 优化：只读取需要的列，使用engine='openpyxl'提高性能
            df = pd.read_excel(
                BytesIO(file_content), 
                skiprows=1,
                engine='openpyxl'
            )
            
            # 验证列名是否存在
            missing_columns = [col for col in cls.COLUMNS if col not in df.columns]
            if missing_columns:
                return {
                    'success': 0,
                    'failed': 1,
                    'questions': [],
                    'errors': [{
                        'row': 0,
                        'field': 'columns',
                        'message': f'Excel文件缺少必需的列: {", ".join(missing_columns)}。请下载标准模板并按照模板格式填写。'
                    }]
                }
            
            # 只保留需要的列
            df = df[cls.COLUMNS]
            

            
            # 优化：过滤空行，避免逐行检查
            df = df[df['题型'].notna() & (df['题型'].astype(str).str.strip() != '')]
            
            questions = []
            errors = []
            
            # 优化：使用批量处理而不是逐行处理
            # 预先转换数据类型
            df['题型'] = df['题型'].astype(str).str.strip()
            df['题目内容'] = df['题目内容'].astype(str).str.strip()
            df['正确答案'] = df['正确答案'].astype(str).str.strip()
            
            # 逐行解析（行号从3开始，因为跳过了表头和格式说明）
            for index, row in df.iterrows():
                # 验证行数据
                result = cls.validate_row(index + 3, row)
                
                if result['valid']:
                    questions.append(result['question'])
                else:
                    errors.extend(result['errors'])
            
            logger.info(f"Excel parsed: {len(questions)} questions, {len(errors)} errors")
            
            return {
                'success': len(questions),
                'failed': len(errors),
                'questions': questions,
                'errors': errors
            }
            
        except Exception as e:
            logger.error(f"Error parsing Excel: {e}", exc_info=True)
            return {
                'success': 0,
                'failed': 1,
                'questions': [],
                'errors': [{
                    'row': 0,
                    'field': 'file',
                    'message': f'Excel文件解析失败: {str(e)}'
                }]
            }
    
    @classmethod
    def _parse_csv(cls, file_content: bytes) -> Dict:
        """解析CSV文件（优化版）"""
        try:
            # 优化：尝试多种编码，使用更高效的读取方式
            encodings = ['utf-8', 'gbk', 'gb2312', 'utf-8-sig']
            df = None
            
            for encoding in encodings:
                try:
                    df = pd.read_csv(
                        BytesIO(file_content), 
                        skiprows=1, 
                        encoding=encoding,
                        dtype=str  # 统一读取为字符串，避免类型推断开销
                    )
                    
                    # 验证列名是否存在
                    missing_columns = [col for col in cls.COLUMNS if col not in df.columns]
                    if missing_columns:
                        return {
                            'success': 0,
                            'failed': 1,
                            'questions': [],
                            'errors': [{
                                'row': 0,
                                'field': 'columns',
                                'message': f'CSV文件缺少必需的列: {", ".join(missing_columns)}。请下载标准模板并按照模板格式填写。'
                            }]
                        }
                    
                    # 只保留需要的列
                    df = df[cls.COLUMNS]
                    break
                except (UnicodeDecodeError, ValueError):
                    continue
            
            if df is None:
                return {
                    'success': 0,
                    'failed': 1,
                    'questions': [],
                    'errors': [{
                        'row': 0,
                        'field': 'file',
                        'message': 'CSV文件编码错误，请使用UTF-8或GBK编码'
                    }]
                }
            
            # 验证列名
            expected_columns = cls.COLUMNS
            if list(df.columns) != expected_columns:
                return {
                    'success': 0,
                    'failed': 1,
                    'questions': [],
                    'errors': [{
                        'row': 0,
                        'field': 'columns',
                        'message': f'CSV列名不匹配。期望: {expected_columns}'
                    }]
                }
            
            # 优化：过滤空行
            df = df[df['题型'].notna() & (df['题型'].str.strip() != '')]
            
            questions = []
            errors = []
            
            # 优化：预处理数据
            df['题型'] = df['题型'].str.strip()
            df['题目内容'] = df['题目内容'].str.strip()
            df['正确答案'] = df['正确答案'].str.strip()
            
            # 逐行解析
            for index, row in df.iterrows():
                # 验证行数据
                result = cls.validate_row(index + 3, row)
                
                if result['valid']:
                    questions.append(result['question'])
                else:
                    errors.extend(result['errors'])
            
            logger.info(f"CSV parsed: {len(questions)} questions, {len(errors)} errors")
            
            return {
                'success': len(questions),
                'failed': len(errors),
                'questions': questions,
                'errors': errors
            }
            
        except Exception as e:
            logger.error(f"Error parsing CSV: {e}", exc_info=True)
            return {
                'success': 0,
                'failed': 1,
                'questions': [],
                'errors': [{
                    'row': 0,
                    'field': 'file',
                    'message': f'CSV文件解析失败: {str(e)}'
                }]
            }
    
    @classmethod
    def validate_row(cls, row_num: int, row: pd.Series) -> Dict:
        """
        验证单行数据
        
        Args:
            row_num: 行号（用于错误提示）
            row: pandas Series对象
            
        Returns:
            Dict: 验证结果
                {
                    'valid': bool,
                    'question': Dict (如果valid=True),
                    'errors': List[Dict] (如果valid=False)
                }
        """
        errors = []
        
        # 验证题型
        question_type_cn = str(row.get('题型', '')).strip()
        if not question_type_cn or question_type_cn == 'nan':
            errors.append({
                'row': row_num,
                'field': '题型',
                'message': '题型不能为空'
            })
        elif question_type_cn not in cls.QUESTION_TYPES:
            errors.append({
                'row': row_num,
                'field': '题型',
                'message': f'题型必须是：选择题、填空题或简答题'
            })
        
        question_type = cls.QUESTION_TYPES.get(question_type_cn, '')
        
        # 验证题目内容
        content = str(row.get('题目内容', '')).strip()
        if not content or content == 'nan':
            errors.append({
                'row': row_num,
                'field': '题目内容',
                'message': '题目内容不能为空'
            })
        
        # 验证选择题选项
        options = {}
        if question_type == 'choice':
            for opt in ['A', 'B', 'C', 'D']:
                opt_value = str(row.get(f'选项{opt}', '')).strip()
                if opt_value and opt_value != 'nan':
                    options[opt] = opt_value
            
            if len(options) < 2:
                errors.append({
                    'row': row_num,
                    'field': '选项',
                    'message': '选择题至少需要2个选项（选项A和选项B）'
                })
        
        # 验证正确答案
        correct_answer = str(row.get('正确答案', '')).strip()
        if not correct_answer or correct_answer == 'nan':
            errors.append({
                'row': row_num,
                'field': '正确答案',
                'message': '正确答案不能为空'
            })
        elif question_type == 'choice':
            # 选择题答案必须是A/B/C/D之一
            if correct_answer.upper() not in ['A', 'B', 'C', 'D']:
                errors.append({
                    'row': row_num,
                    'field': '正确答案',
                    'message': '选择题的正确答案必须是A、B、C或D'
                })
            elif correct_answer.upper() not in options:
                errors.append({
                    'row': row_num,
                    'field': '正确答案',
                    'message': f'正确答案{correct_answer}对应的选项不存在'
                })
        
        # 验证分值
        try:
            score_value = row.get('分值', 0)
            if pd.isna(score_value):
                score = 5  # 默认分值
            else:
                score = int(float(score_value))
                if score <= 0:
                    errors.append({
                        'row': row_num,
                        'field': '分值',
                        'message': '分值必须大于0'
                    })
                elif score > 100:
                    errors.append({
                        'row': row_num,
                        'field': '分值',
                        'message': '分值不能超过100'
                    })
        except (ValueError, TypeError):
            errors.append({
                'row': row_num,
                'field': '分值',
                'message': '分值必须是数字'
            })
            score = 5
        
        # 验证难度（可选）
        difficulty_cn = str(row.get('难度', '')).strip()
        if difficulty_cn and difficulty_cn != 'nan':
            if difficulty_cn not in cls.DIFFICULTIES:
                errors.append({
                    'row': row_num,
                    'field': '难度',
                    'message': '难度必须是：简单、中等或困难'
                })
                difficulty = 'medium'
            else:
                difficulty = cls.DIFFICULTIES[difficulty_cn]
        else:
            difficulty = 'medium'  # 默认难度
        
        # 解析（可选）
        explanation = str(row.get('解析', '')).strip()
        if explanation == 'nan':
            explanation = None
        
        # 如果有错误，返回错误列表
        if errors:
            return {'valid': False, 'errors': errors}
        
        # 构建题目对象
        question = {
            'question_type': question_type,
            'content': content,
            'options': options if question_type == 'choice' else None,
            'correct_answer': correct_answer,
            'score': score,
            'difficulty': difficulty,
            'explanation': explanation
        }
        
        return {'valid': True, 'question': question}


