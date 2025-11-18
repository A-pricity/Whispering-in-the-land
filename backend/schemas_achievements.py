"""
成就系统相关的Pydantic模式
"""
from pydantic import BaseModel, Field
from typing import Optional, Dict, Any
from datetime import datetime
from uuid import UUID


class AchievementTriggerCondition(BaseModel):
    """成就触发条件"""
    event_type: str = Field(..., description="事件类型，如quiz_completed, material_generated等")
    threshold: Optional[int] = Field(None, description="阈值，如完成10次测验")
    target_value: Optional[Any] = Field(None, description="目标值，如得分>=90")
    
    class Config:
        json_schema_extra = {
            "example": {
                "event_type": "quiz_completed",
                "threshold": 10,
                "target_value": None
            }
        }


class AchievementCreate(BaseModel):
    """创建成就"""
    name: str = Field(..., min_length=1, max_length=100, description="成就名称")
    description: str = Field(..., min_length=1, description="成就描述")
    icon_url: Optional[str] = Field(None, max_length=255, description="成就图标URL")
    trigger_condition: Dict[str, Any] = Field(..., description="触发条件JSON")
    points: int = Field(default=0, ge=0, description="成就积分")
    
    class Config:
        json_schema_extra = {
            "example": {
                "name": "初出茅庐",
                "description": "完成第一次测验",
                "icon_url": "https://example.com/icons/first_quiz.png",
                "trigger_condition": {
                    "event_type": "quiz_completed",
                    "threshold": 1
                },
                "points": 10
            }
        }


class AchievementUpdate(BaseModel):
    """更新成就"""
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    description: Optional[str] = Field(None, min_length=1)
    icon_url: Optional[str] = Field(None, max_length=255)
    trigger_condition: Optional[Dict[str, Any]] = None
    points: Optional[int] = Field(None, ge=0)


class AchievementResponse(BaseModel):
    """成就响应"""
    id: UUID
    name: str
    description: str
    icon_url: Optional[str]
    trigger_condition: Dict[str, Any]
    points: int
    created_at: datetime
    
    class Config:
        from_attributes = True


class UserAchievementResponse(BaseModel):
    """用户成就响应"""
    id: UUID
    user_id: UUID
    achievement_id: UUID
    unlocked_at: datetime
    progress: int
    achievement: AchievementResponse
    
    class Config:
        from_attributes = True


class AchievementListResponse(BaseModel):
    """成就列表响应"""
    id: UUID
    name: str
    description: str
    icon_url: Optional[str]
    points: int
    is_unlocked: bool = Field(default=False, description="用户是否已解锁")
    unlocked_at: Optional[datetime] = Field(None, description="解锁时间")
    progress: int = Field(default=0, description="完成进度百分比")
    
    class Config:
        from_attributes = True


class AchievementUnlockNotification(BaseModel):
    """成就解锁通知"""
    type: str = Field(default="achievement_unlocked", description="消息类型")
    achievement_id: UUID
    achievement_name: str
    achievement_description: str
    achievement_icon_url: Optional[str]
    points: int
    unlocked_at: datetime
    
    class Config:
        json_schema_extra = {
            "example": {
                "type": "achievement_unlocked",
                "achievement_id": "123e4567-e89b-12d3-a456-426614174000",
                "achievement_name": "初出茅庐",
                "achievement_description": "完成第一次测验",
                "achievement_icon_url": "https://example.com/icons/first_quiz.png",
                "points": 10,
                "unlocked_at": "2024-01-01T12:00:00Z"
            }
        }


class AchievementProgressUpdate(BaseModel):
    """成就进度更新"""
    type: str = Field(default="achievement_progress", description="消息类型")
    achievement_id: UUID
    achievement_name: str
    progress: int = Field(..., ge=0, le=100, description="进度百分比")
    current_value: int
    target_value: int
    
    class Config:
        json_schema_extra = {
            "example": {
                "type": "achievement_progress",
                "achievement_id": "123e4567-e89b-12d3-a456-426614174000",
                "achievement_name": "勤学苦练",
                "progress": 50,
                "current_value": 5,
                "target_value": 10
            }
        }
