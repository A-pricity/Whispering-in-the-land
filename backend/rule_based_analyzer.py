"""
规则引擎后备方案
当AI服务不可用时，使用基于规则的诗词意境分析
"""
from typing import Dict, Any, List, Optional
import re
import logging
from models import Poetry

logger = logging.getLogger(__name__)


class RuleBasedAnalyzer:
    """基于规则的诗词意境分析器"""
    
    def __init__(self):
        """初始化规则库"""
        self.imagery_rules = self._build_imagery_rules()
        self.emotion_rules = self._build_emotion_rules()
        self.dynasty_styles = self._build_dynasty_styles()
        self.color_mappings = self._build_color_mappings()
        self.composition_rules = self._build_composition_rules()
    
    def analyze(self, poetry: Poetry) -> Dict[str, Any]:
        """
        分析诗词意境
        
        Args:
            poetry: 诗词对象
            
        Returns:
            分析结果字典
        """
        logger.info(f"Rule-based analysis for poetry: {poetry.title}")
        
        # 提取意象
        imagery_elements = self._extract_imagery(poetry.content)
        
        # 分析情感
        emotion = self._analyze_emotion(poetry.content)
        
        # 生成场景描述
        scene_description = self._generate_scene_description(
            imagery_elements, emotion, poetry
        )
        
        # 生成视觉元素描述
        visual_elements = self._generate_visual_elements(imagery_elements)
        
        # 获取色彩方案
        color_palette = self._get_color_palette(imagery_elements, emotion)
        
        # 生成构图建议
        composition_suggestion = self._get_composition_suggestion(imagery_elements)
        
        # 推断时间和天气
        time_and_weather = self._infer_time_weather(poetry.content, imagery_elements)
        
        # 获取朝代特征
        dynasty_characteristics = self._get_dynasty_characteristics(poetry.dynasty)
        
        return {
            "imagery_elements": imagery_elements,
            "visual_elements": visual_elements,
            "emotion": emotion,
            "emotion_description": self._get_emotion_description(emotion),
            "scene_description": scene_description,
            "color_palette": color_palette,
            "composition_suggestion": composition_suggestion,
            "time_and_weather": time_and_weather,
            "dynasty_characteristics": dynasty_characteristics
        }
    
    def _build_imagery_rules(self) -> Dict[str, Dict[str, Any]]:
        """构建意象映射规则库"""
        return {
            # 自然意象
            "月": {
                "visual_desc": "皎洁的月亮悬挂在夜空中，月光如水般洒向大地",
                "emotions": ["思乡", "孤独", "宁静"],
                "colors": ["银白", "淡蓝", "深蓝"],
                "composition": "月亮作为视觉焦点，位于画面上方"
            },
            "山": {
                "visual_desc": "层峦叠嶂的山峰，或雄伟壮观，或秀美如黛",
                "emotions": ["壮志", "孤傲", "宁静"],
                "colors": ["青绿", "墨色", "赭石"],
                "composition": "山峰作为背景或主体，营造纵深感"
            },
            "水": {
                "visual_desc": "清澈的流水，或潺潺小溪，或浩渺江河",
                "emotions": ["流逝", "思绪", "清净"],
                "colors": ["碧绿", "湛蓝", "透明"],
                "composition": "水流引导视线，增加动感"
            },
            "花": {
                "visual_desc": "娇艳的花朵，或含苞待放，或盛开绚烂",
                "emotions": ["美好", "短暂", "希望"],
                "colors": ["粉红", "鲜红", "淡黄"],
                "composition": "花朵作为前景点缀，增加生机"
            },
            "雪": {
                "visual_desc": "纷飞的雪花或皑皑白雪覆盖大地",
                "emotions": ["纯洁", "孤寂", "萧瑟"],
                "colors": ["纯白", "淡蓝", "灰色"],
                "composition": "雪景营造整体氛围，突出季节特征"
            },
            "风": {
                "visual_desc": "微风拂过，树叶摇摆，衣袂飘飘",
                "emotions": ["自由", "变化", "思绪"],
                "colors": ["淡绿", "浅灰"],
                "composition": "通过动态元素表现风的存在"
            },
            "云": {
                "visual_desc": "飘逸的云朵，或轻薄如纱，或厚重如山",
                "emotions": ["飘逸", "变幻", "高远"],
                "colors": ["白色", "灰色", "金色"],
                "composition": "云朵丰富天空层次，增加空间感"
            },
            "树": {
                "visual_desc": "挺拔的树木，或枝繁叶茂，或枯枝萧瑟",
                "emotions": ["坚韧", "生命", "时光"],
                "colors": ["绿色", "褐色", "墨色"],
                "composition": "树木作为垂直元素，增加画面结构"
            },
            
            # 建筑意象
            "楼": {
                "visual_desc": "古典楼阁，飞檐翘角，雕梁画栋",
                "emotions": ["怀古", "登高", "眺望"],
                "colors": ["朱红", "金黄", "墨色"],
                "composition": "楼阁作为主体建筑，突出古典韵味"
            },
            "亭": {
                "visual_desc": "精致的亭台，或临水而建，或立于山巅",
                "emotions": ["雅致", "休憩", "观景"],
                "colors": ["朱红", "青瓦", "白墙"],
                "composition": "亭子作为画面焦点，营造诗意空间"
            },
            "桥": {
                "visual_desc": "古朴的石桥横跨水面，桥下流水潺潺",
                "emotions": ["连接", "思念", "离别"],
                "colors": ["青石", "褐色", "苔绿"],
                "composition": "桥梁连接画面两端，增加空间层次"
            },
            
            # 人物意象
            "人": {
                "visual_desc": "古装人物，或独立远眺，或行走于山水间",
                "emotions": ["孤独", "思考", "漫游"],
                "colors": ["素色", "淡雅"],
                "composition": "人物作为情感载体，通常较小但重要"
            },
            "君": {
                "visual_desc": "威严的君主形象，或朝服加身，或远望江山",
                "emotions": ["威严", "责任", "忧国"],
                "colors": ["金黄", "朱红", "深紫"],
                "composition": "君主形象居中或高位，体现地位"
            },
            
            # 动物意象
            "鸟": {
                "visual_desc": "飞翔的鸟儿，或栖息枝头，或翱翔天际",
                "emotions": ["自由", "归巢", "信使"],
                "colors": ["黑色", "褐色", "彩色"],
                "composition": "鸟儿增加画面动感和生机"
            },
            "雁": {
                "visual_desc": "南飞的大雁排成人字形，或孤雁独飞",
                "emotions": ["思乡", "离别", "季节"],
                "colors": ["灰色", "黑色"],
                "composition": "雁群作为动态元素，暗示时间和情感"
            },
            "马": {
                "visual_desc": "骏马奔腾，或载人远行，或独立草原",
                "emotions": ["豪迈", "征战", "自由"],
                "colors": ["棕色", "黑色", "白色"],
                "composition": "马匹作为动态主体，体现力量和速度"
            }
        }
    
    def _build_emotion_rules(self) -> Dict[str, Dict[str, Any]]:
        """构建情感映射规则库"""
        return {
            "思乡": {
                "keywords": ["故乡", "家", "归", "望", "月", "雁", "梦"],
                "description": "深深的思乡之情，营造温暖而忧伤的氛围",
                "colors": ["暖黄", "橙色", "淡蓝"],
                "atmosphere": "温暖的光线，柔和的色调，远山如黛"
            },
            "孤独": {
                "keywords": ["独", "孤", "寂", "空", "无人", "一人"],
                "description": "孤独寂寞的情感，营造空旷寂静的氛围",
                "colors": ["冷蓝", "灰色", "淡紫"],
                "atmosphere": "空旷的空间，冷色调，简约构图"
            },
            "豪迈": {
                "keywords": ["豪", "壮", "雄", "气", "志", "征", "战"],
                "description": "豪迈壮志的情感，营造雄伟壮观的氛围",
                "colors": ["金黄", "朱红", "深蓝"],
                "atmosphere": "宏大的场面，强烈的对比，动感的构图"
            },
            "悲伤": {
                "keywords": ["悲", "愁", "泪", "哭", "伤", "痛"],
                "description": "悲伤忧愁的情感，营造阴郁沉重的氛围",
                "colors": ["深灰", "暗蓝", "黑色"],
                "atmosphere": "阴沉的天空，低沉的色调，压抑的构图"
            },
            "喜悦": {
                "keywords": ["喜", "乐", "欢", "笑", "庆", "春"],
                "description": "欢乐喜悦的情感，营造明亮欢快的氛围",
                "colors": ["鲜红", "金黄", "翠绿"],
                "atmosphere": "明亮的光线，鲜艳的色彩，活泼的构图"
            },
            "宁静": {
                "keywords": ["静", "安", "闲", "淡", "清", "幽"],
                "description": "宁静安详的情感，营造平和淡雅的氛围",
                "colors": ["淡绿", "浅蓝", "米色"],
                "atmosphere": "柔和的光线，淡雅的色调，平衡的构图"
            },
            "激昂": {
                "keywords": ["激", "昂", "奋", "斗", "进", "冲"],
                "description": "激昂奋进的情感，营造动感强烈的氛围",
                "colors": ["鲜红", "橙色", "金黄"],
                "atmosphere": "强烈的光影对比，动态的构图，上升的线条"
            }
        }
    
    def _build_dynasty_styles(self) -> Dict[str, str]:
        """构建朝代风格映射"""
        return {
            "唐": "唐代风格：色彩浓郁，构图饱满，富丽堂皇，体现盛世气象",
            "宋": "宋代风格：淡雅清秀，注重意境，留白较多，追求诗意美感",
            "元": "元代风格：豪放粗犷，笔墨酣畅，融合多元文化特色",
            "明": "明代风格：工整细腻，色彩鲜明，注重装饰性和规范性",
            "清": "清代风格：精工细作，富贵华丽，融合满汉文化特色",
            "汉": "汉代风格：古朴厚重，线条简洁，体现汉文化的深沉内敛",
            "魏晋": "魏晋风格：飘逸洒脱，追求自然，体现名士风度和玄学思想"
        }
    
    def _build_color_mappings(self) -> Dict[str, List[str]]:
        """构建色彩映射规则"""
        return {
            "春": ["嫩绿", "粉红", "淡黄", "浅蓝"],
            "夏": ["翠绿", "鲜红", "金黄", "湛蓝"],
            "秋": ["金黄", "橙红", "褐色", "深绿"],
            "冬": ["纯白", "淡蓝", "灰色", "墨色"],
            "晨": ["金黄", "橙色", "粉红", "淡蓝"],
            "暮": ["橙红", "紫色", "深蓝", "金黄"],
            "夜": ["深蓝", "黑色", "银白", "紫色"],
            "雨": ["灰色", "淡蓝", "深绿", "银色"],
            "雪": ["纯白", "淡蓝", "灰色", "银色"]
        }
    
    def _build_composition_rules(self) -> Dict[str, str]:
        """构建构图规则"""
        return {
            "山水": "采用三远法构图，近景、中景、远景层次分明",
            "人物": "人物居中或偏侧，与环境形成呼应关系",
            "花鸟": "主体突出，背景简洁，注重疏密对比",
            "建筑": "建筑作为主体，周围环境烘托氛围",
            "抽象": "注重意境营造，虚实结合，留白得当"
        }
    
    def _extract_imagery(self, content: str) -> List[str]:
        """提取诗词中的意象"""
        imagery_elements = []
        
        for imagery, rules in self.imagery_rules.items():
            if imagery in content:
                imagery_elements.append(imagery)
        
        # 如果没有找到预定义意象，尝试提取其他常见词汇
        if not imagery_elements:
            # 提取名词性词汇作为潜在意象
            common_nouns = ["天", "地", "日", "星", "河", "海", "草", "石", "竹", "梅", "兰", "菊"]
            for noun in common_nouns:
                if noun in content:
                    imagery_elements.append(noun)
        
        return imagery_elements[:5]  # 最多返回5个意象
    
    def _analyze_emotion(self, content: str) -> str:
        """分析诗词情感"""
        emotion_scores = {}
        
        for emotion, rules in self.emotion_rules.items():
            score = 0
            for keyword in rules["keywords"]:
                score += content.count(keyword)
            if score > 0:
                emotion_scores[emotion] = score
        
        if emotion_scores:
            # 返回得分最高的情感
            return max(emotion_scores, key=emotion_scores.get)
        
        # 默认情感
        return "宁静"
    
    def _generate_scene_description(
        self,
        imagery_elements: List[str],
        emotion: str,
        poetry: Poetry
    ) -> str:
        """生成场景描述"""
        if not imagery_elements:
            return f"一幅体现{emotion}情感的{poetry.dynasty or '古代'}诗意画面"
        
        # 基于意象组合生成场景
        scene_parts = []
        
        # 添加主要意象
        main_imagery = imagery_elements[0] if imagery_elements else "山水"
        if main_imagery in self.imagery_rules:
            scene_parts.append(self.imagery_rules[main_imagery]["visual_desc"])
        
        # 添加其他意象
        for imagery in imagery_elements[1:3]:  # 最多添加2个辅助意象
            if imagery in self.imagery_rules:
                desc = self.imagery_rules[imagery]["visual_desc"]
                scene_parts.append(f"画面中还有{desc}")
        
        # 添加情感氛围
        if emotion in self.emotion_rules:
            atmosphere = self.emotion_rules[emotion]["atmosphere"]
            scene_parts.append(f"整体氛围：{atmosphere}")
        
        return "；".join(scene_parts)
    
    def _generate_visual_elements(self, imagery_elements: List[str]) -> Dict[str, str]:
        """生成视觉元素描述"""
        visual_elements = {}
        
        for imagery in imagery_elements:
            if imagery in self.imagery_rules:
                visual_elements[imagery] = self.imagery_rules[imagery]["visual_desc"]
            else:
                # 为未预定义的意象生成通用描述
                visual_elements[imagery] = f"画面中的{imagery}，体现其特有的形态和意境"
        
        return visual_elements
    
    def _get_color_palette(self, imagery_elements: List[str], emotion: str) -> List[str]:
        """获取色彩方案"""
        colors = set()
        
        # 从意象获取色彩
        for imagery in imagery_elements:
            if imagery in self.imagery_rules:
                colors.update(self.imagery_rules[imagery]["colors"])
        
        # 从情感获取色彩
        if emotion in self.emotion_rules:
            colors.update(self.emotion_rules[emotion]["colors"])
        
        # 如果没有找到色彩，使用默认方案
        if not colors:
            colors = ["墨色", "淡青", "赭石"]
        
        return list(colors)[:4]  # 最多返回4种颜色
    
    def _get_composition_suggestion(self, imagery_elements: List[str]) -> str:
        """获取构图建议"""
        # 根据主要意象类型确定构图方式
        if not imagery_elements:
            return "采用传统中国画构图方式，注重虚实结合"
        
        main_imagery = imagery_elements[0]
        
        # 根据意象类型选择构图
        if main_imagery in ["山", "水", "云"]:
            return self.composition_rules.get("山水", "采用山水画构图方式")
        elif main_imagery in ["人", "君"]:
            return self.composition_rules.get("人物", "以人物为中心的构图")
        elif main_imagery in ["花", "鸟", "树"]:
            return self.composition_rules.get("花鸟", "花鸟画构图方式")
        elif main_imagery in ["楼", "亭", "桥"]:
            return self.composition_rules.get("建筑", "建筑为主体的构图")
        else:
            return self.composition_rules.get("抽象", "意境为主的构图")
    
    def _infer_time_weather(self, content: str, imagery_elements: List[str]) -> str:
        """推断时间和天气"""
        time_weather = []
        
        # 时间推断
        if any(word in content for word in ["晨", "朝", "早"]):
            time_weather.append("清晨")
        elif any(word in content for word in ["暮", "夕", "晚"]):
            time_weather.append("黄昏")
        elif any(word in content for word in ["夜", "月", "星"]):
            time_weather.append("夜晚")
        elif any(word in content for word in ["午", "日中"]):
            time_weather.append("正午")
        
        # 季节推断
        if any(word in content for word in ["春", "花", "绿", "暖"]):
            time_weather.append("春季")
        elif any(word in content for word in ["夏", "热", "蝉"]):
            time_weather.append("夏季")
        elif any(word in content for word in ["秋", "黄", "落叶", "雁"]):
            time_weather.append("秋季")
        elif any(word in content for word in ["冬", "雪", "寒", "冰"]):
            time_weather.append("冬季")
        
        # 天气推断
        if any(word in content for word in ["雨", "湿", "滴"]):
            time_weather.append("雨天")
        elif any(word in content for word in ["雪", "霜", "冰"]):
            time_weather.append("雪天")
        elif any(word in content for word in ["风", "吹"]):
            time_weather.append("有风")
        elif any(word in content for word in ["晴", "明", "清"]):
            time_weather.append("晴朗")
        
        return "，".join(time_weather) if time_weather else "时间不明，天气适宜"
    
    def _get_dynasty_characteristics(self, dynasty: Optional[str]) -> str:
        """获取朝代艺术特征"""
        if not dynasty:
            return "传统中国画风格，注重意境表达和诗画结合"
        
        # 尝试匹配朝代
        for key, style in self.dynasty_styles.items():
            if key in dynasty:
                return style
        
        # 默认风格
        return f"{dynasty}时期艺术风格，体现当时的文化特色和审美追求"
    
    def _get_emotion_description(self, emotion: str) -> str:
        """获取情感详细描述"""
        if emotion in self.emotion_rules:
            return self.emotion_rules[emotion]["description"]
        return f"体现{emotion}的情感氛围"