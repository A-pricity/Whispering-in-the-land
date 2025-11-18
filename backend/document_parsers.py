"""
文档解析器模块

支持解析多种格式的教学大纲文档：
- DOCX (Microsoft Word)
- PDF
- Markdown
- TXT (纯文本)
"""
from abc import ABC, abstractmethod
from typing import Optional
import logging
import os

logger = logging.getLogger(__name__)


class DocumentParser(ABC):
    """文档解析器抽象基类"""
    
    @abstractmethod
    def parse(self, file_path: str) -> str:
        """
        解析文档并返回文本内容
        
        Args:
            file_path: 文件路径
            
        Returns:
            提取的文本内容
        """
        pass
    
    @abstractmethod
    def supports(self, file_extension: str) -> bool:
        """
        检查是否支持指定的文件扩展名
        
        Args:
            file_extension: 文件扩展名（如 .docx）
            
        Returns:
            是否支持
        """
        pass


class DOCXParser(DocumentParser):
    """DOCX文件解析器"""
    
    def supports(self, file_extension: str) -> bool:
        return file_extension.lower() == '.docx'
    
    def parse(self, file_path: str) -> str:
        """
        解析DOCX文件
        
        使用python-docx库提取文档中的所有段落文本
        """
        try:
            from docx import Document
        except ImportError:
            raise ImportError(
                "python-docx is required for DOCX parsing. "
                "Install it with: pip install python-docx"
            )
        
        try:
            doc = Document(file_path)
            
            # 提取所有段落
            paragraphs = []
            for para in doc.paragraphs:
                text = para.text.strip()
                if text:  # 跳过空段落
                    paragraphs.append(text)
            
            # 提取表格中的文本
            for table in doc.tables:
                for row in table.rows:
                    for cell in row.cells:
                        text = cell.text.strip()
                        if text:
                            paragraphs.append(text)
            
            content = '\n\n'.join(paragraphs)
            logger.info(f"Successfully parsed DOCX file: {file_path}")
            return content
            
        except Exception as e:
            logger.error(f"Failed to parse DOCX file {file_path}: {e}")
            raise ValueError(f"DOCX文件解析失败: {str(e)}")


class PDFParser(DocumentParser):
    """PDF文件解析器"""
    
    def supports(self, file_extension: str) -> bool:
        return file_extension.lower() == '.pdf'
    
    def parse(self, file_path: str) -> str:
        """
        解析PDF文件
        
        优先使用pdfplumber，如果不可用则使用PyPDF2
        """
        # 尝试使用pdfplumber（更好的文本提取质量）
        try:
            import pdfplumber
            return self._parse_with_pdfplumber(file_path)
        except ImportError:
            logger.warning("pdfplumber not available, falling back to PyPDF2")
        
        # 回退到PyPDF2
        try:
            from PyPDF2 import PdfReader
            return self._parse_with_pypdf2(file_path)
        except ImportError:
            raise ImportError(
                "Either pdfplumber or PyPDF2 is required for PDF parsing. "
                "Install with: pip install pdfplumber or pip install PyPDF2"
            )
    
    def _parse_with_pdfplumber(self, file_path: str) -> str:
        """使用pdfplumber解析PDF"""
        import pdfplumber
        
        try:
            pages_text = []
            with pdfplumber.open(file_path) as pdf:
                for page in pdf.pages:
                    text = page.extract_text()
                    if text:
                        pages_text.append(text.strip())
            
            content = '\n\n'.join(pages_text)
            logger.info(f"Successfully parsed PDF file with pdfplumber: {file_path}")
            return content
            
        except Exception as e:
            logger.error(f"Failed to parse PDF file {file_path}: {e}")
            raise ValueError(f"PDF文件解析失败: {str(e)}")
    
    def _parse_with_pypdf2(self, file_path: str) -> str:
        """使用PyPDF2解析PDF"""
        from PyPDF2 import PdfReader
        
        try:
            reader = PdfReader(file_path)
            pages_text = []
            
            for page in reader.pages:
                text = page.extract_text()
                if text:
                    pages_text.append(text.strip())
            
            content = '\n\n'.join(pages_text)
            logger.info(f"Successfully parsed PDF file with PyPDF2: {file_path}")
            return content
            
        except Exception as e:
            logger.error(f"Failed to parse PDF file {file_path}: {e}")
            raise ValueError(f"PDF文件解析失败: {str(e)}")


class MarkdownParser(DocumentParser):
    """Markdown文件解析器"""
    
    def supports(self, file_extension: str) -> bool:
        return file_extension.lower() in ['.md', '.markdown']
    
    def parse(self, file_path: str) -> str:
        """
        解析Markdown文件
        
        直接读取文本内容，保留Markdown格式
        """
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            logger.info(f"Successfully parsed Markdown file: {file_path}")
            return content.strip()
            
        except UnicodeDecodeError:
            # 尝试其他编码
            try:
                with open(file_path, 'r', encoding='gbk') as f:
                    content = f.read()
                logger.info(f"Successfully parsed Markdown file with GBK encoding: {file_path}")
                return content.strip()
            except Exception as e:
                logger.error(f"Failed to parse Markdown file {file_path}: {e}")
                raise ValueError(f"Markdown文件解析失败: {str(e)}")
        except Exception as e:
            logger.error(f"Failed to parse Markdown file {file_path}: {e}")
            raise ValueError(f"Markdown文件解析失败: {str(e)}")


class TXTParser(DocumentParser):
    """TXT文件解析器"""
    
    def supports(self, file_extension: str) -> bool:
        return file_extension.lower() == '.txt'
    
    def parse(self, file_path: str) -> str:
        """
        解析TXT文件
        
        尝试多种编码读取纯文本文件
        """
        encodings = ['utf-8', 'gbk', 'gb2312', 'latin-1']
        
        for encoding in encodings:
            try:
                with open(file_path, 'r', encoding=encoding) as f:
                    content = f.read()
                
                logger.info(f"Successfully parsed TXT file with {encoding} encoding: {file_path}")
                return content.strip()
                
            except UnicodeDecodeError:
                continue
            except Exception as e:
                logger.error(f"Failed to parse TXT file {file_path}: {e}")
                raise ValueError(f"TXT文件解析失败: {str(e)}")
        
        raise ValueError(f"TXT文件解析失败: 无法识别文件编码")


class DocumentParserFactory:
    """文档解析器工厂"""
    
    def __init__(self):
        self._parsers = [
            DOCXParser(),
            PDFParser(),
            MarkdownParser(),
            TXTParser()
        ]
    
    def get_parser(self, file_path: str) -> Optional[DocumentParser]:
        """
        根据文件路径获取合适的解析器
        
        Args:
            file_path: 文件路径
            
        Returns:
            对应的解析器，如果不支持则返回None
        """
        file_extension = os.path.splitext(file_path)[1]
        
        for parser in self._parsers:
            if parser.supports(file_extension):
                return parser
        
        return None
    
    def parse(self, file_path: str) -> str:
        """
        解析文档
        
        Args:
            file_path: 文件路径
            
        Returns:
            提取的文本内容
            
        Raises:
            ValueError: 如果文件格式不支持或解析失败
        """
        if not os.path.exists(file_path):
            raise ValueError(f"文件不存在: {file_path}")
        
        parser = self.get_parser(file_path)
        if not parser:
            file_extension = os.path.splitext(file_path)[1]
            raise ValueError(f"不支持的文件格式: {file_extension}")
        
        return parser.parse(file_path)
    
    def register_parser(self, parser: DocumentParser):
        """
        注册新的解析器
        
        Args:
            parser: 解析器实例
        """
        self._parsers.append(parser)


# 创建全局解析器工厂实例
parser_factory = DocumentParserFactory()


def parse_document(file_path: str) -> str:
    """
    便捷函数：解析文档
    
    Args:
        file_path: 文件路径
        
    Returns:
        提取的文本内容
    """
    return parser_factory.parse(file_path)
