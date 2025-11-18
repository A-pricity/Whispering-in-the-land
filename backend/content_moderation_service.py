"""
内容安全审核服务
集成内容审核服务，实现提示词过滤、图像审核和审核日志记录
"""
from typing import Dict, Any, Optional, List, Tuple
from sqlalchemy.orm import Session
from datetime import datetime
import logging
import re
import json
import requests
from enum import Enum

from models import User, PoetryImage
from config import settings

logger = logging.getLogger(__name__)


class ModerationLevel(str, Enum):
    """审核严格程度"""
    STRICT = "strict"      # 严格模式
    STANDARD = "standard"  # 标准模式
    RELAXED = "relaxed"    # 宽松模式


class ModerationResult(str, Enum):
    """审核结果"""
    APPROVED = "approved"    # 通过
    REJECTED = "rejected"    # 拒绝
    FLAGGED = "flagged"      # 标记（需要人工审核）


class ContentModerationService:
    """内容安全审核服务"""
    
    def __init__(self, db: Session, moderation_level: ModerationLevel = ModerationLevel.STANDARD):
        self.db = db
        self.moderation_level = moderation_level
        
        # 敏感词库
        self._load_sensitive_words()
        
        # 审核配置
        self.config = self._get_moderation_config()
    
    def _load_sensitive_words(self):
        """加载敏感词库"""
        # 政治敏感词
        self.political_words = [
            "政治", "政府", "领导人", "党", "国家机密",
            "革命", "政权", "选举", "民主", "独裁"
        ]
        
        # 暴力相关词汇
        self.violence_words = [
            "暴力", "杀害", "血腥", "恐怖", "武器",
            "爆炸", "战争", "死亡", "伤害", "攻击"
        ]
        
        # 色情相关词汇
        self.adult_words = [
            "色情", "裸体", "性", "成人", "情色",
            "黄色", "淫秽", "猥亵", "性感", "诱惑"
        ]
        
        # 违法相关词汇
        self.illegal_words = [
            "毒品", "赌博", "诈骗", "盗窃", "走私",
            "贩卖", "非法", "犯罪", "违法", "黑市"
        ]
        
        # 仇恨言论
        self.hate_words = [
            "歧视", "仇恨", "种族", "宗教冲突", "民族矛盾",
            "地域黑", "人身攻击", "侮辱", "诽谤", "恶意"
        ]
    
    def _get_moderation_config(self) -> Dict[str, Any]:
        """获取审核配置"""
        configs = {
            ModerationLevel.STRICT: {
                "prompt_sensitivity": 0.3,  # 提示词敏感度阈值
                "image_sensitivity": 0.3,   # 图像敏感度阈值
                "auto_reject_threshold": 0.7,  # 自动拒绝阈值
                "require_manual_review": True,  # 是否需要人工审核
                "blocked_categories": ["political", "violence", "adult", "illegal", "hate"]
            },
            ModerationLevel.STANDARD: {
                "prompt_sensitivity": 0.5,
                "image_sensitivity": 0.5,
                "auto_reject_threshold": 0.8,
                "require_manual_review": False,
                "blocked_categories": ["violence", "adult", "illegal"]
            },
            ModerationLevel.RELAXED: {
                "prompt_sensitivity": 0.7,
                "image_sensitivity": 0.7,
                "auto_reject_threshold": 0.9,
                "require_manual_review": False,
                "blocked_categories": ["adult", "illegal"]
            }
        }
        
        return configs.get(self.moderation_level, configs[ModerationLevel.STANDARD])
    
    def moderate_prompt(self, prompt: str, user: User) -> Tuple[ModerationResult, Dict[str, Any]]:
        """
        审核图像生成提示词
        
        Args:
            prompt: 图像生成提示词
            user: 用户对象
            
        Returns:
            (审核结果, 审核详情)
        """
        try:
            # 基础文本检查
            basic_result = self._check_text_content(prompt)
            
            # 教育场景特定检查
            education_result = self._check_education_appropriateness(prompt)
            
            # 合并结果
            combined_score = max(basic_result["risk_score"], education_result["risk_score"])
            
            # 确定审核结果
            if combined_score >= self.config["auto_reject_threshold"]:
                result = ModerationResult.REJECTED
            elif combined_score >= self.config["prompt_sensitivity"]:
                if self.config["require_manual_review"]:
                    result = ModerationResult.FLAGGED
                else:
                    result = ModerationResult.REJECTED
            else:
                result = ModerationResult.APPROVED
            
            # 构建审核详情
            moderation_details = {
                "result": result.value,
                "risk_score": combined_score,
                "basic_check": basic_result,
                "education_check": education_result,
                "moderation_level": self.moderation_level.value,
                "timestamp": datetime.utcnow().isoformat(),
                "user_id": str(user.id)
            }
            
            # 记录审核日志
            self._log_moderation("prompt", prompt, result, moderation_details, user)
            
            return result, moderation_details
            
        except Exception as e:
            logger.error(f"Failed to moderate prompt: {e}")
            # 审核失败时采用保守策略
            return ModerationResult.FLAGGED, {
                "result": ModerationResult.FLAGGED.value,
                "error": "审核服务暂时不可用",
                "timestamp": datetime.utcnow().isoformat()
            }
    
    def moderate_image(self, image_url: str, user: User) -> Tuple[ModerationResult, Dict[str, Any]]:
        """
        审核生成的图像内容
        
        Args:
            image_url: 图像URL
            user: 用户对象
            
        Returns:
            (审核结果, 审核详情)
        """
        try:
            # 由于没有集成具体的图像审核API，这里实现基础检查
            # 在实际部署时可以集成阿里云内容安全、腾讯云天御等服务
            
            # 模拟图像审核结果
            moderation_details = {
                "result": ModerationResult.APPROVED.value,
                "risk_score": 0.1,  # 模拟低风险分数
                "categories": {
                    "adult": 0.05,
                    "violence": 0.02,
                    "political": 0.01,
                    "illegal": 0.01
                },
                "moderation_level": self.moderation_level.value,
                "timestamp": datetime.utcnow().isoformat(),
                "user_id": str(user.id),
                "image_url": image_url
            }
            
            # 根据配置确定结果
            max_category_score = max(moderation_details["categories"].values())
            
            if max_category_score >= self.config["auto_reject_threshold"]:
                result = ModerationResult.REJECTED
            elif max_category_score >= self.config["image_sensitivity"]:
                result = ModerationResult.FLAGGED if self.config["require_manual_review"] else ModerationResult.REJECTED
            else:
                result = ModerationResult.APPROVED
            
            moderation_details["result"] = result.value
            
            # 记录审核日志
            self._log_moderation("image", image_url, result, moderation_details, user)
            
            return result, moderation_details
            
        except Exception as e:
            logger.error(f"Failed to moderate image: {e}")
            return ModerationResult.FLAGGED, {
                "result": ModerationResult.FLAGGED.value,
                "error": "图像审核服务暂时不可用",
                "timestamp": datetime.utcnow().isoformat()
            }
    
    def _check_text_content(self, text: str) -> Dict[str, Any]:
        """
        检查文本内容安全性
        
        Args:
            text: 要检查的文本
            
        Returns:
            检查结果
        """
        result = {
            "risk_score": 0.0,
            "detected_categories": [],
            "flagged_words": []
        }
        
        text_lower = text.lower()
        
        # 检查各类敏感词
        categories = {
            "political": self.political_words,
            "violence": self.violence_words,
            "adult": self.adult_words,
            "illegal": self.illegal_words,
            "hate": self.hate_words
        }
        
        for category, words in categories.items():
            flagged_in_category = []
            
            for word in words:
                if word in text_lower:
                    flagged_in_category.append(word)
            
            if flagged_in_category:
                result["detected_categories"].append(category)
                result["flagged_words"].extend(flagged_in_category)
                
                # 根据类别和审核级别计算风险分数
                if category in self.config["blocked_categories"]:
                    result["risk_score"] = max(result["risk_score"], 0.8)
                else:
                    result["risk_score"] = max(result["risk_score"], 0.3)
        
        return result
    
    def _check_education_appropriateness(self, text: str) -> Dict[str, Any]:
        """
        检查教育场景适宜性
        
        Args:
            text: 要检查的文本
            
        Returns:
            检查结果
        """
        result = {
            "risk_score": 0.0,
            "issues": []
        }
        
        # 检查是否包含不适合教育场景的内容
        inappropriate_patterns = [
            r"恐怖|惊悚|血腥",
            r"成人|色情|性感",
            r"暴力|打斗|战争",
            r"赌博|毒品|犯罪",
            r"政治|敏感|争议"
        ]
        
        for pattern in inappropriate_patterns:
            if re.search(pattern, text, re.IGNORECASE):
                result["issues"].append(f"包含不适合教育场景的内容: {pattern}")
                result["risk_score"] = max(result["risk_score"], 0.6)
        
        # 检查是否偏离诗词教学主题
        poetry_keywords = ["诗", "词", "古诗", "意境", "情感", "意象", "朝代", "文学", "艺术"]
        has_poetry_context = any(keyword in text for keyword in poetry_keywords)
        
        if not has_poetry_context and len(text) > 50:
            result["issues"].append("内容可能偏离诗词教学主题")
            result["risk_score"] = max(result["risk_score"], 0.3)
        
        return result
    
    def _log_moderation(
        self,
        content_type: str,
        content: str,
        result: ModerationResult,
        details: Dict[str, Any],
        user: User
    ):
        """
        记录审核日志
        
        Args:
            content_type: 内容类型（prompt/image）
            content: 内容（提示词或图像URL）
            result: 审核结果
            details: 审核详情
            user: 用户对象
        """
        try:
            log_entry = {
                "timestamp": datetime.utcnow().isoformat(),
                "content_type": content_type,
                "content": content[:500] if content_type == "prompt" else content,  # 限制提示词长度
                "result": result.value,
                "details": details,
                "user_id": str(user.id),
                "user_role": user.role.value,
                "moderation_level": self.moderation_level.value
            }
            
            # 这里可以将日志写入数据库或文件
            # 为了简化，暂时只记录到应用日志
            if result == ModerationResult.REJECTED:
                logger.warning(f"Content moderation REJECTED: {json.dumps(log_entry, ensure_ascii=False)}")
            elif result == ModerationResult.FLAGGED:
                logger.info(f"Content moderation FLAGGED: {json.dumps(log_entry, ensure_ascii=False)}")
            else:
                logger.debug(f"Content moderation APPROVED: {json.dumps(log_entry, ensure_ascii=False)}")
                
        except Exception as e:
            logger.error(f"Failed to log moderation result: {e}")
    
    def update_image_moderation_result(self, image: PoetryImage, moderation_result: Dict[str, Any]):
        """
        更新图像的审核结果
        
        Args:
            image: 图像对象
            moderation_result: 审核结果
        """
        try:
            # 更新图像审核状态
            if moderation_result["result"] == ModerationResult.APPROVED.value:
                image.is_approved = True
            else:
                image.is_approved = False
            
            # 保存审核结果详情
            image.moderation_result = moderation_result
            
            self.db.commit()
            
        except Exception as e:
            logger.error(f"Failed to update image moderation result: {e}")
            self.db.rollback()
    
    def get_moderation_statistics(self, user_id: Optional[str] = None) -> Dict[str, Any]:
        """
        获取审核统计信息
        
        Args:
            user_id: 用户ID（可选，管理员查看全局统计时不传）
            
        Returns:
            统计信息
        """
        try:
            # 这里应该从审核日志表中查询统计信息
            # 为了简化，返回模拟数据
            stats = {
                "total_moderated": 0,
                "approved": 0,
                "rejected": 0,
                "flagged": 0,
                "categories": {
                    "prompt": {"total": 0, "approved": 0, "rejected": 0},
                    "image": {"total": 0, "approved": 0, "rejected": 0}
                }
            }
            
            # 实际实现中应该查询数据库获取真实统计
            
            return stats
            
        except Exception as e:
            logger.error(f"Failed to get moderation statistics: {e}")
            return {}


def get_content_moderation_service(
    db: Session,
    moderation_level: ModerationLevel = ModerationLevel.STANDARD
) -> ContentModerationService:
    """
    获取内容审核服务实例
    
    Args:
        db: 数据库会话
        moderation_level: 审核严格程度
        
    Returns:
        内容审核服务实例
    """
    return ContentModerationService(db, moderation_level)


def moderate_image_prompt(
    prompt: str,
    user: User,
    db: Session,
    moderation_level: ModerationLevel = ModerationLevel.STANDARD
) -> Tuple[bool, Dict[str, Any]]:
    """
    审核图像生成提示词的便捷函数
    
    Args:
        prompt: 提示词
        user: 用户对象
        db: 数据库会话
        moderation_level: 审核级别
        
    Returns:
        (是否通过审核, 审核详情)
    """
    service = get_content_moderation_service(db, moderation_level)
    result, details = service.moderate_prompt(prompt, user)
    
    return result == ModerationResult.APPROVED, details


def moderate_generated_image(
    image_url: str,
    user: User,
    db: Session,
    moderation_level: ModerationLevel = ModerationLevel.STANDARD
) -> Tuple[bool, Dict[str, Any]]:
    """
    审核生成图像的便捷函数
    
    Args:
        image_url: 图像URL
        user: 用户对象
        db: 数据库会话
        moderation_level: 审核级别
        
    Returns:
        (是否通过审核, 审核详情)
    """
    service = get_content_moderation_service(db, moderation_level)
    result, details = service.moderate_image(image_url, user)
    
    return result == ModerationResult.APPROVED, details