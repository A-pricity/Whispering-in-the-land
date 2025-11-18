# 设计文档 - 诗词意境图像生成功能

## 概述

诗词意境图像生成功能是平台的核心特色功能，通过集成多个AI图像生成服务（魔搭、智谱、OpenAI等），为教师和学生提供将诗词意境可视化的能力。本设计基于现有的异步任务架构（Celery）、WebSocket实时通信、API密钥管理和AI服务适配器模式，实现高效、可扩展的图像生成解决方案。

### 核心价值
- **教学增强**: 帮助教师直观展示诗词意境，提升教学效果
- **创意表达**: 支持学生根据个人理解创作意境图像
- **知识融合**: 将诗词的意象、情感、背景等知识点可视化
- **多服务商支持**: 灵活选择不同AI服务商，平衡效果、成本和速度

## 架构设计

### 系统架构图

```
┌─────────────────────────────────────────────────────────────┐
│                        前端应用层                              │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐      │
│  │ 图像生成界面  │  │ 图像画廊     │  │ 参数配置     │      │
│  └──────────────┘  └──────────────┘  └──────────────┘      │
└─────────────────────────────────────────────────────────────┘
                            │
                    HTTP/WebSocket
                            │
┌─────────────────────────────────────────────────────────────┐
│                        后端API层                              │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐      │
│  │ 图像生成API  │  │ WebSocket    │  │ 图像管理API  │      │
│  └──────────────┘  └──────────────┘  └──────────────┘      │
└─────────────────────────────────────────────────────────────┘
                            │
                    任务队列 (Redis)
                            │
┌─────────────────────────────────────────────────────────────┐
│                      Celery异步任务层                         │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐      │
│  │ 提示词构建   │  │ 图像生成     │  │ 内容审核     │      │
│  └──────────────┘  └──────────────┘  └──────────────┘      │
└─────────────────────────────────────────────────────────────┘
                            │
                    AI服务适配器层
                            │
┌─────────────────────────────────────────────────────────────┐
│                      AI服务提供商                             │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐      │
│  │ 魔搭         │  │ 智谱         │  │ OpenAI       │      │
│  └──────────────┘  └──────────────┘  └──────────────┘      │
└─────────────────────────────────────────────────────────────┘
```

### 技术栈
- **后端框架**: FastAPI
- **异步任务**: Celery + Redis
- **实时通信**: WebSocket
- **数据库**: PostgreSQL
- **AI服务**: 魔搭/智谱/OpenAI (通过适配器模式)
- **加密**: Fernet (API密钥加密存储)

## 组件与接口设计

### 1. 数据模型设计

#### 1.1 PoetryImage 模型

```python
class ImageStyle(str, enum.Enum):
    """图像艺术风格"""
    INK_WASH = "ink_wash"          # 水墨画
    GONGBI = "gongbi"              # 工笔画
    OIL_PAINTING = "oil_painting"  # 油画
    MODERN_ILLUSTRATION = "modern_illustration"  # 现代插画
    WATERCOLOR = "watercolor"      # 水彩画

class ImageSize(str, enum.Enum):
    """图像尺寸"""
    SQUARE = "1024x1024"    # 方形
    LANDSCAPE = "1792x1024" # 横向
    PORTRAIT = "1024x1792"  # 纵向

class ImageQuality(str, enum.Enum):
    """图像质量"""
    STANDARD = "standard"   # 标准
    HD = "hd"              # 高清

class ImageGenerationType(str, enum.Enum):
    """图像生成类型"""
    TEACHER_TEACHING = "teacher_teaching"  # 教师教学用图
    STUDENT_CREATIVE = "student_creative"  # 学生创意图
    KNOWLEDGE_FUSION = "knowledge_fusion"  # 知识融合图

class RegenerationMode(str, enum.Enum):
    """重新生成模式"""
    FULL = "full"              # 完全重新生成
    REFINE = "refine"          # 微调（保持整体风格）
    INPAINT = "inpaint"        # 局部重绘

class RefinementType(str, enum.Enum):
    """微调类型"""
    ADJUST_COLOR = "adjust_color"           # 调整色彩
    ADJUST_COMPOSITION = "adjust_composition"  # 调整构图
    ADJUST_DETAIL = "adjust_detail"         # 调整细节
    ADJUST_LIGHTING = "adjust_lighting"     # 调整光影
    ADJUST_ATMOSPHERE = "adjust_atmosphere" # 调整氛围

class PoetryImage(Base):
    """诗词意境图像表"""
    __tablename__ = "poetry_images"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    poetry_id = Column(UUID(as_uuid=True), ForeignKey("poetry.id"), nullable=False, index=True)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    
    # 图像信息
    image_url = Column(String(500), nullable=False)
    image_path = Column(String(500), nullable=True)  # 本地存储路径（可选）
    
    # 生成参数
    generation_type = Column(SQLEnum(ImageGenerationType), nullable=False, index=True)
    prompt = Column(Text, nullable=False)  # 完整的图像生成提示词
    user_description = Column(Text, nullable=True)  # 用户提供的描述
    style = Column(SQLEnum(ImageStyle), nullable=False)
    size = Column(SQLEnum(ImageSize), nullable=False)
    quality = Column(SQLEnum(ImageQuality), nullable=False)
    
    # 知识融合信息
    knowledge_points = Column(JSON, nullable=True)  # 融合的知识点
    
    # 服务商信息
    provider = Column(SQLEnum(ServiceProvider), nullable=False)
    model_name = Column(String(100), nullable=True)
    
    # 版本管理
    parent_image_id = Column(UUID(as_uuid=True), ForeignKey("poetry_images.id"), nullable=True)
    version = Column(Integer, default=1)
    adjustment_instruction = Column(Text, nullable=True)  # 调整指令
    
    # 再生成模式
    regeneration_mode = Column(SQLEnum(RegenerationMode), nullable=True)
    refinement_type = Column(SQLEnum(RefinementType), nullable=True)
    refinement_strength = Column(Float, nullable=True)  # 微调强度 0-1
    
    # 局部重绘信息
    inpaint_mask_path = Column(String(500), nullable=True)  # 遮罩图像路径
    inpaint_coordinates = Column(JSON, nullable=True)  # 重绘区域坐标
    
    # 分享与可见性
    is_shared_to_class = Column(Boolean, default=False)
    class_id = Column(UUID(as_uuid=True), ForeignKey("classes.id"), nullable=True)
    is_public = Column(Boolean, default=False)
    
    # 统计信息
    generation_time = Column(Float, nullable=True)  # 生成耗时（秒）
    view_count = Column(Integer, default=0)
    
    # 审核状态
    is_approved = Column(Boolean, default=True)
    moderation_result = Column(JSON, nullable=True)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # 关系
    poetry = relationship("Poetry", backref="images")
    user = relationship("User", backref="poetry_images")
    parent_image = relationship("PoetryImage", remote_side=[id], backref="versions")
    class_obj = relationship("Class", backref="shared_images")
```

#### 1.2 ImageGenerationTask 模型

```python
class ImageGenerationTask(Base):
    """图像生成任务表"""
    __tablename__ = "image_generation_tasks"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    poetry_id = Column(UUID(as_uuid=True), ForeignKey("poetry.id"), nullable=False, index=True)
    
    # 任务信息
    celery_task_id = Column(String(255), unique=True, nullable=False, index=True)
    status = Column(SQLEnum(TaskStatus), default=TaskStatus.PENDING, index=True)
    
    # 生成参数
    generation_type = Column(SQLEnum(ImageGenerationType), nullable=False)
    prompt = Column(Text, nullable=False)
    user_description = Column(Text, nullable=True)
    style = Column(SQLEnum(ImageStyle), nullable=False)
    size = Column(SQLEnum(ImageSize), nullable=False)
    quality = Column(SQLEnum(ImageQuality), nullable=False)
    knowledge_points = Column(JSON, nullable=True)
    
    # 服务商信息
    provider = Column(SQLEnum(ServiceProvider), nullable=False)
    
    # 结果信息
    result_image_id = Column(UUID(as_uuid=True), ForeignKey("poetry_images.id"), nullable=True)
    error_message = Column(Text, nullable=True)
    
    # 时间统计
    started_at = Column(DateTime(timezone=True), nullable=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # 关系
    user = relationship("User", backref="image_tasks")
    poetry = relationship("Poetry", backref="image_tasks")
    result_image = relationship("PoetryImage", backref="generation_task")
```

### 2. API接口设计

#### 2.1 图像生成接口

**POST /api/poetry-images/generate**

请求体:
```json
{
  "poetry_id": "uuid",
  "generation_type": "teacher_teaching",
  "user_description": "强调月光的清冷感",
  "style": "ink_wash",
  "size": "1024x1024",
  "quality": "hd",
  "knowledge_points": ["意象:月", "情感:思乡"],
  "provider": "modelscope"
}
```

响应:
```json
{
  "task_id": "uuid",
  "status": "pending",
  "message": "图像生成任务已创建"
}
```

#### 2.2 图像再生成接口

**POST /api/poetry-images/{image_id}/regenerate**

请求体:
```json
{
  "adjustment_instruction": "增加色彩饱和度，改变画面构图为近景",
  "style": "gongbi",
  "size": "1792x1024",
  "regeneration_mode": "full"
}
```

#### 2.2.1 图像微调接口

**POST /api/poetry-images/{image_id}/refine**

支持基于原图进行细微调整，保持整体风格不变。

请求体:
```json
{
  "refinement_type": "adjust_color|adjust_composition|adjust_detail",
  "refinement_instruction": "让月光更明亮一些",
  "strength": 0.7
}
```

响应:
```json
{
  "task_id": "uuid",
  "status": "pending",
  "message": "图像微调任务已创建"
}
```

#### 2.2.2 图像局部重绘接口

**POST /api/poetry-images/{image_id}/inpaint**

支持对图像的特定区域进行重绘。

请求体:
```json
{
  "mask_data": "base64编码的遮罩图像",
  "inpaint_instruction": "将这个区域的山改为更高耸的山峰",
  "mask_coordinates": {
    "x": 100,
    "y": 150,
    "width": 300,
    "height": 200
  }
}
```

响应:
```json
{
  "task_id": "uuid",
  "status": "pending",
  "message": "局部重绘任务已创建"
}
```

#### 2.3 图像列表接口

**GET /api/poetry-images**

查询参数:
- `poetry_id`: 诗词ID（可选）
- `generation_type`: 生成类型（可选）
- `page`: 页码
- `page_size`: 每页数量

#### 2.4 图像详情接口

**GET /api/poetry-images/{image_id}**

响应:
```json
{
  "id": "uuid",
  "poetry": {
    "id": "uuid",
    "title": "静夜思",
    "author": "李白"
  },
  "image_url": "https://...",
  "generation_type": "teacher_teaching",
  "prompt": "完整提示词...",
  "style": "ink_wash",
  "knowledge_points": ["意象:月", "情感:思乡"],
  "version": 2,
  "parent_image_id": "uuid",
  "versions": [
    {"id": "uuid", "version": 1, "created_at": "..."},
    {"id": "uuid", "version": 2, "created_at": "..."}
  ],
  "created_at": "2024-01-01T00:00:00Z"
}
```

#### 2.5 图像分享接口

**POST /api/poetry-images/{image_id}/share**

请求体:
```json
{
  "class_id": "uuid",
  "description": "这是李白《静夜思》的意境图"
}
```

#### 2.6 图像更新接口

**PATCH /api/poetry-images/{image_id}**

支持更新图像的元数据（不包括图像本身）。

请求体:
```json
{
  "user_description": "更新后的创作说明",
  "knowledge_points": ["意象:月", "情感:思乡", "背景:唐代"],
  "is_shared_to_class": true,
  "class_id": "uuid"
}
```

响应:
```json
{
  "id": "uuid",
  "user_description": "更新后的创作说明",
  "knowledge_points": ["意象:月", "情感:思乡", "背景:唐代"],
  "is_shared_to_class": true,
  "updated_at": "2024-01-01T00:00:00Z"
}
```

#### 2.7 图像删除接口

**DELETE /api/poetry-images/{image_id}**

删除指定的图像及其所有版本（可选）。

查询参数:
- `delete_versions`: 是否同时删除所有子版本（默认false）

响应:
```json
{
  "message": "图像已删除",
  "deleted_count": 1
}
```

权限要求:
- 只有图像创建者可以删除
- 删除后无法恢复

#### 2.8 批量删除接口

**POST /api/poetry-images/batch-delete**

批量删除多个图像。

请求体:
```json
{
  "image_ids": ["uuid1", "uuid2", "uuid3"],
  "delete_versions": false
}
```

响应:
```json
{
  "message": "批量删除完成",
  "deleted_count": 3,
  "failed_ids": []
}
```

#### 2.9 任务状态查询接口

**GET /api/poetry-images/tasks/{task_id}**

响应:
```json
{
  "task_id": "uuid",
  "status": "completed",
  "progress": 100,
  "result_image_id": "uuid",
  "error_message": null
}
```

### 2.10 完整的CRUD路由示例

```python
# routers/poetry_images.py

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from uuid import UUID

from database import get_db
from auth import get_current_user
from models import User, PoetryImage
from schemas import (
    ImageGenerationRequest,
    ImageRegenerationRequest,
    ImageUpdateRequest,
    ImageResponse,
    ImageListResponse,
    BatchDeleteRequest
)
from services.image_generation_service import ImageGenerationService

router = APIRouter(prefix="/api/poetry-images", tags=["poetry-images"])

# Create - 生成新图像
@router.post("/generate", response_model=dict)
async def generate_image(
    request: ImageGenerationRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """生成诗词意境图像"""
    service = ImageGenerationService(db)
    task = await service.create_generation_task(
        user_id=current_user.id,
        poetry_id=request.poetry_id,
        generation_params=request
    )
    return {
        "task_id": str(task.id),
        "status": task.status.value,
        "message": "图像生成任务已创建"
    }

# Read - 获取图像列表
@router.get("", response_model=ImageListResponse)
def get_images(
    poetry_id: Optional[UUID] = Query(None),
    generation_type: Optional[str] = Query(None),
    style: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """获取用户的图像列表"""
    service = ImageGenerationService(db)
    
    filters = {}
    if poetry_id:
        filters['poetry_id'] = poetry_id
    if generation_type:
        filters['generation_type'] = generation_type
    if style:
        filters['style'] = style
    
    images, total = service.get_user_images(
        user_id=current_user.id,
        filters=filters,
        page=page,
        page_size=page_size
    )
    
    return {
        "images": images,
        "total": total,
        "page": page,
        "page_size": page_size
    }

# Read - 获取图像详情
@router.get("/{image_id}", response_model=ImageResponse)
def get_image(
    image_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """获取图像详情"""
    service = ImageGenerationService(db)
    image = service.get_image_by_id(image_id, current_user.id)
    
    if not image:
        raise HTTPException(status_code=404, detail="图像不存在")
    
    # 增加浏览次数
    image.view_count += 1
    db.commit()
    
    return image

# Update - 更新图像元数据
@router.patch("/{image_id}", response_model=ImageResponse)
def update_image(
    image_id: UUID,
    request: ImageUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """更新图像元数据"""
    service = ImageGenerationService(db)
    
    try:
        image = service.update_image(
            image_id=image_id,
            user_id=current_user.id,
            update_data=request.dict(exclude_unset=True)
        )
        return image
    except PermissionError:
        raise HTTPException(status_code=403, detail="无权限更新此图像")
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

# Delete - 删除图像
@router.delete("/{image_id}")
def delete_image(
    image_id: UUID,
    delete_versions: bool = Query(False),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """删除图像"""
    service = ImageGenerationService(db)
    
    try:
        deleted_count = service.delete_image(
            image_id=image_id,
            user_id=current_user.id,
            delete_versions=delete_versions
        )
        return {
            "message": "图像已删除",
            "deleted_count": deleted_count
        }
    except PermissionError:
        raise HTTPException(status_code=403, detail="无权限删除此图像")
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

# Delete - 批量删除
@router.post("/batch-delete")
def batch_delete_images(
    request: BatchDeleteRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """批量删除图像"""
    service = ImageGenerationService(db)
    
    deleted_count, failed_ids = service.batch_delete_images(
        image_ids=request.image_ids,
        user_id=current_user.id,
        delete_versions=request.delete_versions
    )
    
    return {
        "message": "批量删除完成",
        "deleted_count": deleted_count,
        "failed_ids": [str(id) for id in failed_ids]
    }

# 其他操作
@router.post("/{image_id}/regenerate")
async def regenerate_image(
    image_id: UUID,
    request: ImageRegenerationRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """重新生成图像"""
    service = ImageGenerationService(db)
    
    task = await service.regenerate_image(
        user_id=current_user.id,
        parent_image_id=image_id,
        adjustment_instruction=request.adjustment_instruction,
        regeneration_mode=request.regeneration_mode,
        new_params=request.dict(exclude_unset=True)
    )
    
    return {
        "task_id": str(task.id),
        "status": task.status.value,
        "message": "图像再生成任务已创建"
    }

@router.post("/{image_id}/share")
def share_image(
    image_id: UUID,
    class_id: UUID,
    description: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """分享图像到班级"""
    service = ImageGenerationService(db)
    
    try:
        image = service.share_image_to_class(
            image_id=image_id,
            user_id=current_user.id,
            class_id=class_id,
            description=description
        )
        return {
            "message": "图像已分享到班级",
            "image_id": str(image.id)
        }
    except PermissionError:
        raise HTTPException(status_code=403, detail="只有教师可以分享图像到班级")

@router.get("/{image_id}/versions", response_model=List[ImageResponse])
def get_image_versions(
    image_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """获取图像的所有版本"""
    service = ImageGenerationService(db)
    versions = service.get_image_versions(image_id, current_user.id)
    return versions
```

### 3. 核心服务组件

#### 3.1 PromptBuilder 服务

智能提示词构建服务，负责分析诗词并生成高质量的图像生成提示词。

```python
class PromptBuilder:
    """图像生成提示词构建器"""
    
    def build_prompt(
        self,
        poetry: Poetry,
        generation_type: ImageGenerationType,
        user_description: Optional[str] = None,
        knowledge_points: Optional[List[str]] = None,
        style: ImageStyle = ImageStyle.INK_WASH
    ) -> str:
        """
        构建图像生成提示词
        
        Args:
            poetry: 诗词对象
            generation_type: 生成类型
            user_description: 用户描述
            knowledge_points: 知识点列表
            style: 艺术风格
            
        Returns:
            完整的图像生成提示词
        """
        pass
    
    def extract_imagery(self, poetry: Poetry) -> List[str]:
        """提取诗词意象"""
        pass
    
    def analyze_emotion(self, poetry: Poetry) -> str:
        """分析诗词情感"""
        pass
    
    def get_dynasty_style(self, dynasty: str) -> str:
        """获取朝代艺术风格描述"""
        pass
```

#### 3.2 ImageGenerationService 服务

图像生成核心服务，协调整个生成流程。

```python
class ImageGenerationService:
    """图像生成服务"""
    
    def __init__(self, db: Session):
        self.db = db
        self.prompt_builder = PromptBuilder()
    
    async def create_generation_task(
        self,
        user_id: UUID,
        poetry_id: UUID,
        generation_params: ImageGenerationParams
    ) -> ImageGenerationTask:
        """
        创建图像生成任务
        
        Args:
            user_id: 用户ID
            poetry_id: 诗词ID
            generation_params: 生成参数
            
        Returns:
            任务对象
        """
        pass
    
    async def regenerate_image(
        self,
        user_id: UUID,
        parent_image_id: UUID,
        adjustment_instruction: str,
        regeneration_mode: RegenerationMode = RegenerationMode.FULL,
        new_params: Optional[Dict] = None
    ) -> ImageGenerationTask:
        """
        重新生成图像
        
        Args:
            user_id: 用户ID
            parent_image_id: 父图像ID
            adjustment_instruction: 调整指令
            regeneration_mode: 再生成模式（完全重生成/微调/局部重绘）
            new_params: 新参数
            
        Returns:
            任务对象
        """
        pass
    
    async def refine_image(
        self,
        user_id: UUID,
        parent_image_id: UUID,
        refinement_type: RefinementType,
        refinement_instruction: str,
        strength: float = 0.7
    ) -> ImageGenerationTask:
        """
        微调图像
        
        保持原图整体风格，只进行细微调整
        
        Args:
            user_id: 用户ID
            parent_image_id: 父图像ID
            refinement_type: 微调类型
            refinement_instruction: 微调指令
            strength: 微调强度 (0-1)
            
        Returns:
            任务对象
        """
        pass
    
    async def inpaint_image(
        self,
        user_id: UUID,
        parent_image_id: UUID,
        mask_data: str,
        inpaint_instruction: str,
        mask_coordinates: Optional[Dict] = None
    ) -> ImageGenerationTask:
        """
        局部重绘图像
        
        Args:
            user_id: 用户ID
            parent_image_id: 父图像ID
            mask_data: 遮罩图像数据（base64）
            inpaint_instruction: 重绘指令
            mask_coordinates: 遮罩区域坐标
            
        Returns:
            任务对象
        """
        pass
    
    def get_user_images(
        self,
        user_id: UUID,
        filters: Optional[Dict] = None,
        page: int = 1,
        page_size: int = 20
    ) -> Tuple[List[PoetryImage], int]:
        """
        获取用户的图像列表
        
        Args:
            user_id: 用户ID
            filters: 筛选条件（poetry_id, generation_type, style等）
            page: 页码
            page_size: 每页数量
            
        Returns:
            (图像列表, 总数)
        """
        pass
    
    def get_image_by_id(
        self,
        image_id: UUID,
        user_id: Optional[UUID] = None
    ) -> Optional[PoetryImage]:
        """
        获取图像详情
        
        Args:
            image_id: 图像ID
            user_id: 用户ID（用于权限检查）
            
        Returns:
            图像对象，如果不存在或无权限则返回None
        """
        pass
    
    def update_image(
        self,
        image_id: UUID,
        user_id: UUID,
        update_data: Dict[str, Any]
    ) -> PoetryImage:
        """
        更新图像元数据
        
        Args:
            image_id: 图像ID
            user_id: 用户ID（用于权限检查）
            update_data: 更新数据
            
        Returns:
            更新后的图像对象
            
        Raises:
            PermissionError: 无权限更新
            ValueError: 图像不存在
        """
        pass
    
    def delete_image(
        self,
        image_id: UUID,
        user_id: UUID,
        delete_versions: bool = False
    ) -> int:
        """
        删除图像
        
        Args:
            image_id: 图像ID
            user_id: 用户ID（用于权限检查）
            delete_versions: 是否同时删除所有子版本
            
        Returns:
            删除的图像数量
            
        Raises:
            PermissionError: 无权限删除
            ValueError: 图像不存在
        """
        pass
    
    def batch_delete_images(
        self,
        image_ids: List[UUID],
        user_id: UUID,
        delete_versions: bool = False
    ) -> Tuple[int, List[UUID]]:
        """
        批量删除图像
        
        Args:
            image_ids: 图像ID列表
            user_id: 用户ID（用于权限检查）
            delete_versions: 是否同时删除所有子版本
            
        Returns:
            (成功删除数量, 失败的ID列表)
        """
        pass
    
    def get_image_versions(
        self,
        image_id: UUID,
        user_id: Optional[UUID] = None
    ) -> List[PoetryImage]:
        """
        获取图像的所有版本
        
        Args:
            image_id: 图像ID（可以是任意版本）
            user_id: 用户ID（用于权限检查）
            
        Returns:
            版本列表（按版本号排序）
        """
        pass
    
    def share_image_to_class(
        self,
        image_id: UUID,
        user_id: UUID,
        class_id: UUID,
        description: Optional[str] = None
    ) -> PoetryImage:
        """
        分享图像到班级
        
        Args:
            image_id: 图像ID
            user_id: 用户ID（必须是教师）
            class_id: 班级ID
            description: 分享说明
            
        Returns:
            更新后的图像对象
            
        Raises:
            PermissionError: 无权限分享（非教师或非班级教师）
        """
        pass
```



#### 3.3 AI服务适配器扩展

扩展现有的 `AIServiceAdapter` 以支持图像生成。

```python
class AIServiceAdapter(ABC):
    """AI服务适配器基类（扩展）"""
    
    @abstractmethod
    def generate_image(
        self,
        prompt: str,
        size: str = "1024x1024",
        quality: str = "standard",
        style: Optional[str] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """
        图像生成
        
        Args:
            prompt: 提示词
            size: 图像尺寸
            quality: 图像质量
            style: 艺术风格
            **kwargs: 其他参数
            
        Returns:
            {
                "image_url": "https://...",
                "revised_prompt": "修订后的提示词",
                "model": "使用的模型名称"
            }
        """
        pass

class ModelScopeImageAdapter(AIServiceAdapter):
    """魔搭图像生成适配器"""
    
    def generate_image(self, prompt: str, **kwargs) -> Dict[str, Any]:
        """使用魔搭生成图像"""
        try:
            import requests
            
            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json"
            }
            
            data = {
                "model": kwargs.get('model', 'wanx-v1'),
                "input": {
                    "prompt": prompt,
                    "negative_prompt": kwargs.get('negative_prompt', ''),
                },
                "parameters": {
                    "size": kwargs.get('size', '1024*1024'),
                    "n": 1,
                    "seed": kwargs.get('seed'),
                    "style": kwargs.get('style', '<auto>')
                }
            }
            
            response = requests.post(
                "https://dashscope.aliyuncs.com/api/v1/services/aigc/text2image/image-synthesis",
                headers=headers,
                json=data,
                timeout=120
            )
            
            if response.status_code != 200:
                raise Exception(f"API returned status {response.status_code}: {response.text}")
            
            result = response.json()
            
            if result.get('output') and result['output'].get('results'):
                image_url = result['output']['results'][0]['url']
                return {
                    "image_url": image_url,
                    "revised_prompt": prompt,
                    "model": data['model']
                }
            else:
                raise Exception(f"Unexpected response format: {result}")
                
        except Exception as e:
            logger.error(f"ModelScope image generation failed: {e}")
            raise AIServiceException(
                message=str(e),
                provider="modelscope",
                error_code="IMAGE_GENERATION_ERROR"
            )

class ZhipuImageAdapter(AIServiceAdapter):
    """智谱图像生成适配器（CogView）"""
    
    def generate_image(self, prompt: str, **kwargs) -> Dict[str, Any]:
        """使用智谱CogView生成图像"""
        try:
            from zhipuai import ZhipuAI
            
            client = ZhipuAI(api_key=self.api_key)
            
            response = client.images.generations(
                model=kwargs.get('model', 'cogview-3'),
                prompt=prompt,
                size=kwargs.get('size', '1024x1024'),
                quality=kwargs.get('quality', 'standard'),
                style=kwargs.get('style')
            )
            
            return {
                "image_url": response.data[0].url,
                "revised_prompt": prompt,
                "model": kwargs.get('model', 'cogview-3')
            }
            
        except Exception as e:
            logger.error(f"Zhipu image generation failed: {e}")
            raise AIServiceException(
                message=str(e),
                provider="zhipu",
                error_code="IMAGE_GENERATION_ERROR"
            )

class OpenAIImageAdapter(AIServiceAdapter):
    """OpenAI图像生成适配器（DALL-E）"""
    
    def generate_image(self, prompt: str, **kwargs) -> Dict[str, Any]:
        """使用OpenAI DALL-E生成图像"""
        try:
            from openai import OpenAI
            
            client = OpenAI(api_key=self.api_key)
            
            response = client.images.generate(
                model=kwargs.get('model', 'dall-e-3'),
                prompt=prompt,
                size=kwargs.get('size', '1024x1024'),
                quality=kwargs.get('quality', 'standard'),
                n=1
            )
            
            return {
                "image_url": response.data[0].url,
                "revised_prompt": response.data[0].revised_prompt,
                "model": kwargs.get('model', 'dall-e-3')
            }
            
        except Exception as e:
            logger.error(f"OpenAI image generation failed: {e}")
            raise AIServiceException(
                message=str(e),
                provider="openai",
                error_code="IMAGE_GENERATION_ERROR"
            )
    
    def edit_image(
        self,
        image_url: str,
        prompt: str,
        mask_url: Optional[str] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """
        图像编辑（DALL-E 2支持）
        
        Args:
            image_url: 原始图像URL
            prompt: 编辑提示词
            mask_url: 遮罩图像URL（可选，用于局部重绘）
            **kwargs: 其他参数
            
        Returns:
            编辑后的图像信息
        """
        try:
            from openai import OpenAI
            import requests
            from io import BytesIO
            
            client = OpenAI(api_key=self.api_key)
            
            # 下载原始图像
            image_response = requests.get(image_url)
            image_file = BytesIO(image_response.content)
            image_file.name = "image.png"
            
            # 如果有遮罩，下载遮罩图像
            mask_file = None
            if mask_url:
                mask_response = requests.get(mask_url)
                mask_file = BytesIO(mask_response.content)
                mask_file.name = "mask.png"
            
            # 调用编辑API
            response = client.images.edit(
                model="dall-e-2",  # 只有DALL-E 2支持编辑
                image=image_file,
                mask=mask_file,
                prompt=prompt,
                n=1,
                size=kwargs.get('size', '1024x1024')
            )
            
            return {
                "image_url": response.data[0].url,
                "revised_prompt": prompt,
                "model": "dall-e-2"
            }
            
        except Exception as e:
            logger.error(f"OpenAI image editing failed: {e}")
            raise AIServiceException(
                message=str(e),
                provider="openai",
                error_code="IMAGE_EDIT_ERROR"
            )
    
    def create_variation(self, image_url: str, **kwargs) -> Dict[str, Any]:
        """
        创建图像变体（微调）
        
        Args:
            image_url: 原始图像URL
            **kwargs: 其他参数
            
        Returns:
            变体图像信息
        """
        try:
            from openai import OpenAI
            import requests
            from io import BytesIO
            
            client = OpenAI(api_key=self.api_key)
            
            # 下载原始图像
            image_response = requests.get(image_url)
            image_file = BytesIO(image_response.content)
            image_file.name = "image.png"
            
            # 调用变体API
            response = client.images.create_variation(
                model="dall-e-2",
                image=image_file,
                n=1,
                size=kwargs.get('size', '1024x1024')
            )
            
            return {
                "image_url": response.data[0].url,
                "revised_prompt": "variation",
                "model": "dall-e-2"
            }
            
        except Exception as e:
            logger.error(f"OpenAI image variation failed: {e}")
            raise AIServiceException(
                message=str(e),
                provider="openai",
                error_code="IMAGE_VARIATION_ERROR"
            )
```

### 4. Celery异步任务

#### 4.1 图像生成任务

```python
# poetry_image_tasks.py

from celery import Task
from tasks import celery_app
from sqlalchemy.orm import Session
from database import SessionLocal
from models import ImageGenerationTask, PoetryImage, Poetry, User, APIKey, TaskStatus
from ai_adapters import ModelScopeImageAdapter, ZhipuImageAdapter, OpenAIImageAdapter
from websocket_manager import manager
import logging
from datetime import datetime
from uuid import UUID

logger = logging.getLogger(__name__)

class ImageGenerationTaskBase(Task):
    """图像生成任务基类"""
    
    def on_failure(self, exc, task_id, args, kwargs, einfo):
        """任务失败回调"""
        db = SessionLocal()
        try:
            task = db.query(ImageGenerationTask).filter(
                ImageGenerationTask.celery_task_id == task_id
            ).first()
            
            if task:
                task.status = TaskStatus.FAILED
                task.error_message = str(exc)
                task.completed_at = datetime.utcnow()
                db.commit()
                
                # 通过WebSocket通知用户
                asyncio.run(manager.send_personal_message(
                    {
                        "type": "image_generation_failed",
                        "task_id": str(task.id),
                        "error": str(exc)
                    },
                    str(task.user_id)
                ))
        finally:
            db.close()

@celery_app.task(bind=True, base=ImageGenerationTaskBase, max_retries=3)
def generate_poetry_image_task(self, task_id: str):
    """
    诗词意境图像生成任务
    
    Args:
        task_id: ImageGenerationTask的ID
    """
    db = SessionLocal()
    
    try:
        # 获取任务信息
        task = db.query(ImageGenerationTask).filter(
            ImageGenerationTask.id == UUID(task_id)
        ).first()
        
        if not task:
            raise Exception(f"Task {task_id} not found")
        
        # 更新任务状态
        task.status = TaskStatus.PROCESSING
        task.started_at = datetime.utcnow()
        db.commit()
        
        # 通知用户任务开始
        import asyncio
        asyncio.run(manager.send_personal_message(
            {
                "type": "image_generation_started",
                "task_id": str(task.id),
                "progress": 10
            },
            str(task.user_id)
        ))
        
        # 获取用户的API密钥
        api_key = db.query(APIKey).filter(
            APIKey.user_id == task.user_id,
            APIKey.provider == task.provider,
            APIKey.function_type == "image_generation",
            APIKey.is_active == True
        ).first()
        
        if not api_key:
            raise Exception(f"No active API key found for provider {task.provider}")
        
        # 解密API密钥
        from encryption_service import EncryptionService
        encryption_service = EncryptionService()
        decrypted_key = encryption_service.decrypt(api_key.encrypted_key)
        
        # 选择适配器
        adapter_map = {
            "modelscope": ModelScopeImageAdapter,
            "zhipu": ZhipuImageAdapter,
            "openai": OpenAIImageAdapter
        }
        
        adapter_class = adapter_map.get(task.provider.value)
        if not adapter_class:
            raise Exception(f"Unsupported provider: {task.provider}")
        
        adapter = adapter_class(decrypted_key)
        
        # 通知进度
        asyncio.run(manager.send_personal_message(
            {
                "type": "image_generation_progress",
                "task_id": str(task.id),
                "progress": 30,
                "message": "正在生成图像..."
            },
            str(task.user_id)
        ))
        
        # 调用AI服务生成图像
        generation_start = datetime.utcnow()
        
        result = adapter.generate_image(
            prompt=task.prompt,
            size=task.size.value,
            quality=task.quality.value,
            style=task.style.value
        )
        
        generation_time = (datetime.utcnow() - generation_start).total_seconds()
        
        # 通知进度
        asyncio.run(manager.send_personal_message(
            {
                "type": "image_generation_progress",
                "task_id": str(task.id),
                "progress": 70,
                "message": "图像生成完成，正在保存..."
            },
            str(task.user_id)
        ))
        
        # 获取诗词信息
        poetry = db.query(Poetry).filter(Poetry.id == task.poetry_id).first()
        
        # 创建图像记录
        poetry_image = PoetryImage(
            poetry_id=task.poetry_id,
            user_id=task.user_id,
            image_url=result['image_url'],
            generation_type=task.generation_type,
            prompt=task.prompt,
            user_description=task.user_description,
            style=task.style,
            size=task.size,
            quality=task.quality,
            knowledge_points=task.knowledge_points,
            provider=task.provider,
            model_name=result.get('model'),
            generation_time=generation_time
        )
        
        db.add(poetry_image)
        db.flush()
        
        # 更新任务状态
        task.status = TaskStatus.COMPLETED
        task.result_image_id = poetry_image.id
        task.completed_at = datetime.utcnow()
        db.commit()
        
        # 通知用户任务完成
        asyncio.run(manager.send_personal_message(
            {
                "type": "image_generation_completed",
                "task_id": str(task.id),
                "image_id": str(poetry_image.id),
                "image_url": poetry_image.image_url,
                "progress": 100
            },
            str(task.user_id)
        ))
        
        logger.info(f"Image generation task {task_id} completed successfully")
        
        return {
            "status": "success",
            "image_id": str(poetry_image.id),
            "image_url": poetry_image.image_url
        }
        
    except Exception as e:
        logger.error(f"Image generation task {task_id} failed: {e}")
        
        if task:
            task.status = TaskStatus.FAILED
            task.error_message = str(e)
            task.completed_at = datetime.utcnow()
            db.commit()
        
        # 重试逻辑
        if self.request.retries < self.max_retries:
            raise self.retry(exc=e, countdown=60 * (self.request.retries + 1))
        
        raise
        
    finally:
        db.close()
```

### 5. WebSocket实时通信

利用现有的 `ConnectionManager`，实现图像生成进度的实时推送。

消息格式:
```json
{
  "type": "image_generation_started|progress|completed|failed",
  "task_id": "uuid",
  "progress": 0-100,
  "message": "状态消息",
  "image_id": "uuid",
  "image_url": "https://...",
  "error": "错误信息"
}
```

### 6. 提示词构建策略

#### 6.1 提示词模板

```python
class PromptTemplates:
    """提示词模板"""
    
    BASE_TEMPLATE = """
创作一幅{style}风格的中国古典诗词意境图。

诗词信息:
- 标题: {title}
- 作者: {author}
- 朝代: {dynasty}
- 内容: {content}

意境要素:
{imagery_elements}

情感氛围: {emotion}

艺术风格: {art_style_description}

{user_description}

{knowledge_fusion}

要求:
- 画面构图符合{dynasty}时期的审美特点
- 色调体现诗词的情感基调
- 细节刻画精致，富有诗意
- 避免现代元素
"""
    
    KNOWLEDGE_FUSION_TEMPLATE = """
知识点融合:
{knowledge_points_description}
请在画面中突出表现这些知识点。
"""
    
    ADJUSTMENT_TEMPLATE = """
基于以下原始提示词进行调整:
{original_prompt}

用户调整要求:
{adjustment_instruction}

请根据调整要求修改画面。
"""
```

#### 6.2 智能意境分析与提示词生成

为了更准确地理解诗词意境并生成高质量的图像提示词，我们采用**两阶段AI处理**方案：

**阶段1: 诗词意境深度分析（使用文本生成AI）**
- 输入：诗词原文、作者、朝代、已有注释
- 输出：结构化的意境分析结果

**阶段2: 图像提示词生成（基于意境分析）**
- 输入：意境分析结果 + 用户描述 + 生成参数
- 输出：优化的图像生成提示词

```python
class IntelligentPromptBuilder:
    """智能提示词构建器（基于AI分析）"""
    
    def __init__(self, db: Session):
        self.db = db
        self.text_ai_service = None  # 文本生成AI服务
    
    async def build_prompt(
        self,
        poetry: Poetry,
        generation_type: ImageGenerationType,
        user_description: Optional[str] = None,
        knowledge_points: Optional[List[str]] = None,
        style: ImageStyle = ImageStyle.INK_WASH
    ) -> Dict[str, Any]:
        """
        构建图像生成提示词（两阶段处理）
        
        Returns:
            {
                "prompt": "最终图像生成提示词",
                "analysis": "意境分析结果",
                "imagery_elements": ["意象1", "意象2"],
                "emotion": "情感基调",
                "scene_description": "场景描述"
            }
        """
        # 阶段1: 深度分析诗词意境
        analysis = await self._analyze_poetry_imagery(poetry, user_description)
        
        # 阶段2: 基于分析结果生成图像提示词
        prompt = await self._generate_image_prompt(
            poetry=poetry,
            analysis=analysis,
            style=style,
            generation_type=generation_type,
            knowledge_points=knowledge_points
        )
        
        return {
            "prompt": prompt,
            "analysis": analysis,
            "imagery_elements": analysis.get("imagery_elements", []),
            "emotion": analysis.get("emotion", ""),
            "scene_description": analysis.get("scene_description", "")
        }
    
    async def _analyze_poetry_imagery(
        self,
        poetry: Poetry,
        user_description: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        阶段1: 使用AI深度分析诗词意境
        
        这一步使用文本生成AI（如GPT、Qwen等）来理解诗词的深层含义
        """
        # 获取用户的文本生成API密钥
        api_key = self._get_active_text_generation_key(poetry.user_id)
        
        if not api_key:
            # 如果没有配置AI，使用规则引擎作为后备方案
            return self._fallback_rule_based_analysis(poetry)
        
        # 构建意境分析提示词
        analysis_prompt = f"""
请深入分析以下古诗词的意境，提供结构化的分析结果：

诗词信息：
- 标题：{poetry.title}
- 作者：{poetry.author}
- 朝代：{poetry.dynasty or "未知"}
- 内容：
{poetry.content}

{f"- 已有注释：{poetry.annotation}" if poetry.annotation else ""}
{f"- 用户理解：{user_description}" if user_description else ""}

请按以下JSON格式输出分析结果：
{{
  "imagery_elements": ["意象1", "意象2", ...],  // 诗中的具体意象（如"明月"、"霜"、"故乡"）
  "visual_elements": {{  // 每个意象的视觉化描述
    "意象1": "详细的视觉描述",
    "意象2": "详细的视觉描述"
  }},
  "emotion": "主要情感",  // 如"思乡"、"豪迈"、"悲伤"等
  "emotion_description": "情感的详细描述和氛围营造建议",
  "scene_description": "整体场景描述",  // 时间、地点、环境
  "color_palette": ["主色调1", "主色调2"],  // 建议的色彩方案
  "composition_suggestion": "构图建议",  // 如"近景特写"、"远景全景"
  "time_and_weather": "时间和天气",  // 如"深夜"、"月明星稀"
  "dynasty_characteristics": "朝代艺术特征"  // 该朝代的艺术风格特点
}}

注意：
1. 意象要具体，避免抽象概念
2. 视觉描述要详细，便于图像生成
3. 色彩和构图建议要符合诗词意境
4. 考虑朝代的艺术风格特点
"""
        
        try:
            # 调用文本生成AI
            adapter = self._get_text_adapter(api_key)
            response = await adapter.generate_text(
                prompt=analysis_prompt,
                temperature=0.3,  # 较低温度保证分析的准确性
                response_format="json"
            )
            
            # 解析JSON响应
            import json
            analysis = json.loads(response)
            
            # 验证必需字段
            required_fields = ["imagery_elements", "emotion", "scene_description"]
            if not all(field in analysis for field in required_fields):
                logger.warning("AI analysis missing required fields, using fallback")
                return self._fallback_rule_based_analysis(poetry)
            
            return analysis
            
        except Exception as e:
            logger.error(f"AI imagery analysis failed: {e}")
            # 失败时使用规则引擎
            return self._fallback_rule_based_analysis(poetry)
    
    async def _generate_image_prompt(
        self,
        poetry: Poetry,
        analysis: Dict[str, Any],
        style: ImageStyle,
        generation_type: ImageGenerationType,
        knowledge_points: Optional[List[str]] = None
    ) -> str:
        """
        阶段2: 基于意境分析生成图像提示词
        """
        # 获取风格描述
        style_description = self._get_style_description(style)
        
        # 构建图像生成提示词
        prompt_parts = []
        
        # 1. 基础风格和质量要求
        prompt_parts.append(f"创作一幅{style_description}的中国古典诗词意境图")
        
        # 2. 场景描述
        prompt_parts.append(f"场景：{analysis['scene_description']}")
        
        # 3. 具体意象（使用AI分析的视觉化描述）
        if "visual_elements" in analysis:
            visual_desc = []
            for imagery, description in analysis["visual_elements"].items():
                visual_desc.append(f"{imagery}：{description}")
            prompt_parts.append("画面元素：" + "；".join(visual_desc))
        
        # 4. 情感氛围
        if "emotion_description" in analysis:
            prompt_parts.append(f"情感氛围：{analysis['emotion_description']}")
        
        # 5. 色彩方案
        if "color_palette" in analysis:
            colors = "、".join(analysis["color_palette"])
            prompt_parts.append(f"色彩基调：{colors}")
        
        # 6. 构图建议
        if "composition_suggestion" in analysis:
            prompt_parts.append(f"构图：{analysis['composition_suggestion']}")
        
        # 7. 时间和天气
        if "time_and_weather" in analysis:
            prompt_parts.append(f"时间与天气：{analysis['time_and_weather']}")
        
        # 8. 朝代艺术特征
        if "dynasty_characteristics" in analysis:
            prompt_parts.append(f"艺术风格：{analysis['dynasty_characteristics']}")
        
        # 9. 知识点融合
        if knowledge_points:
            kp_desc = self._format_knowledge_points(knowledge_points, analysis)
            if kp_desc:
                prompt_parts.append(f"重点突出：{kp_desc}")
        
        # 10. 质量要求
        prompt_parts.append("要求：画面构图精美，细节丰富，富有诗意，避免现代元素")
        
        # 组合成完整提示词
        final_prompt = "\n\n".join(prompt_parts)
        
        return final_prompt
    
    def _fallback_rule_based_analysis(self, poetry: Poetry) -> Dict[str, Any]:
        """
        后备方案：基于规则的意境分析
        当AI服务不可用时使用
        """
        # 规则库（扩展版，包含边界处理）
        IMAGERY_MAPPING = {
            # 自然景物
            "月": {"visual": "明月高悬，月光如水，洒落大地", "color": ["银白", "淡蓝"]},
            "山": {"visual": "远山层叠，山峦起伏，云雾缭绕", "color": ["青黛", "墨绿"]},
            "水": {"visual": "江水悠悠，波光粼粼，水天一色", "color": ["碧蓝", "青绿"]},
            "花": {"visual": "花开烂漫，花瓣飘零，芬芳四溢", "color": ["粉红", "嫩黄"]},
            "雪": {"visual": "白雪皑皑，银装素裹，天地一片洁白", "color": ["纯白", "淡蓝"]},
            "风": {"visual": "微风拂面，衣袂飘飘，树叶摇曳", "color": ["透明", "淡青"]},
            "云": {"visual": "白云悠悠，云卷云舒，变幻莫测", "color": ["洁白", "淡灰"]},
            "雨": {"visual": "细雨绵绵，烟雨朦胧，雨丝如织", "color": ["灰蓝", "烟灰"]},
            "鸟": {"visual": "飞鸟掠过，鸟鸣山涧，展翅翱翔", "color": ["黑色", "褐色"]},
            "树": {"visual": "古树参天，枝叶繁茂，树影婆娑", "color": ["墨绿", "褐色"]},
            
            # 建筑与人文
            "楼": {"visual": "高楼耸立，飞檐翘角，雕梁画栋", "color": ["朱红", "金黄"]},
            "桥": {"visual": "小桥流水，拱桥横跨，倒影如画", "color": ["青石", "木褐"]},
            "船": {"visual": "扁舟一叶，渔船点点，帆影远去", "color": ["木褐", "白帆"]},
            "灯": {"visual": "灯火阑珊，烛光摇曳，万家灯火", "color": ["橙黄", "暖红"]},
            
            # 时令节气
            "春": {"visual": "春意盎然，万物复苏，生机勃勃", "color": ["嫩绿", "粉红"]},
            "夏": {"visual": "绿树成荫，荷花盛开，蝉鸣阵阵", "color": ["浓绿", "粉荷"]},
            "秋": {"visual": "秋高气爽，层林尽染，落叶纷飞", "color": ["金黄", "橙红"]},
            "冬": {"visual": "寒冬腊月，冰封雪冻，万籁俱寂", "color": ["银白", "冷灰"]},
        }
        
        EMOTION_MAPPING = {
            "思乡": {
                "description": "画面营造思念故乡的忧伤氛围，色调偏冷，意境深远",
                "colors": ["冷蓝", "灰白", "淡墨"],
                "composition": "远景构图，强调距离感和孤独感"
            },
            "豪迈": {
                "description": "画面气势磅礴，色彩浓烈，充满力量感和豪情",
                "colors": ["深红", "金黄", "浓墨"],
                "composition": "大场景全景，强调气势和广阔"
            },
            "悲伤": {
                "description": "画面凄凉萧瑟，色调灰暗，营造悲凉氛围",
                "colors": ["灰暗", "冷色", "淡墨"],
                "composition": "低角度构图，强调压抑和沉重"
            },
            "喜悦": {
                "description": "画面明快欢愉，色彩鲜艳，充满生机和活力",
                "colors": ["明黄", "粉红", "翠绿"],
                "composition": "明亮构图，强调欢快和生动"
            },
            "宁静": {
                "description": "画面安详平和，色调柔和，营造静谧氛围",
                "colors": ["淡青", "浅灰", "柔白"],
                "composition": "平衡构图，强调和谐与宁静"
            },
            "孤独": {
                "description": "画面空旷寂寥，留白较多，突出孤独感",
                "colors": ["冷灰", "淡蓝", "空白"],
                "composition": "大量留白，主体偏小"
            },
            "激昂": {
                "description": "画面动感强烈，色彩对比鲜明，充满张力",
                "colors": ["烈红", "深黑", "亮白"],
                "composition": "对角线构图，强调动态和冲突"
            }
        }
        
        DYNASTY_STYLE_MAPPING = {
            "唐": "唐代工笔画风格，色彩浓郁华丽，线条流畅优美，注重细节刻画",
            "宋": "宋代水墨画风格，淡雅清新，意境深远，注重留白和意境营造",
            "元": "元代文人画风格，笔墨洒脱，追求神韵，强调写意",
            "明": "明代院体画风格，工整细腻，富丽堂皇，色彩明快",
            "清": "清代文人画风格，简约写意，笔墨洒脱，追求意境"
        }
        
        # 提取意象
        imagery_elements = []
        visual_elements = {}
        colors = set()
        
        content = poetry.content
        for imagery, details in IMAGERY_MAPPING.items():
            if imagery in content:
                imagery_elements.append(imagery)
                visual_elements[imagery] = details["visual"]
                colors.update(details["color"])
        
        # 边界处理：如果没有匹配到任何意象，使用通用描述
        if not imagery_elements:
            imagery_elements = ["诗词意境"]
            visual_elements["诗词意境"] = "根据诗词内容营造相应的画面氛围"
            colors = {"淡雅", "古典"}
        
        # 分析情感（简单关键词匹配）
        emotion = "宁静"  # 默认情感
        emotion_keywords = {
            "思": "思乡", "乡": "思乡", "故": "思乡",
            "悲": "悲伤", "愁": "悲伤", "泪": "悲伤",
            "喜": "喜悦", "乐": "喜悦", "笑": "喜悦",
            "豪": "豪迈", "壮": "豪迈", "雄": "豪迈",
            "孤": "孤独", "独": "孤独", "寂": "孤独"
        }
        
        for keyword, emo in emotion_keywords.items():
            if keyword in content or (poetry.annotation and keyword in poetry.annotation):
                emotion = emo
                break
        
        # 获取情感详情（边界处理）
        emotion_details = EMOTION_MAPPING.get(
            emotion,
            {
                "description": "画面营造诗词的整体氛围和意境",
                "colors": ["淡雅", "古典"],
                "composition": "平衡构图，注重意境表达"
            }
        )
        
        # 朝代风格（边界处理）
        dynasty_style = DYNASTY_STYLE_MAPPING.get(
            poetry.dynasty,
            "中国传统绘画风格，注重意境营造和笔墨韵味"
        )
        
        # 场景描述
        scene_description = f"{poetry.title}的诗词意境，{emotion}的氛围"
        
        return {
            "imagery_elements": imagery_elements,
            "visual_elements": visual_elements,
            "emotion": emotion,
            "emotion_description": emotion_details["description"],
            "scene_description": scene_description,
            "color_palette": list(colors) if colors else emotion_details["colors"],
            "composition_suggestion": emotion_details["composition"],
            "time_and_weather": self._infer_time_weather(content),
            "dynasty_characteristics": dynasty_style
        }
    
    def _infer_time_weather(self, content: str) -> str:
        """推断时间和天气"""
        time_keywords = {
            "夜": "夜晚", "晚": "傍晚", "晨": "清晨", "朝": "早晨",
            "午": "正午", "昏": "黄昏", "暮": "暮色"
        }
        
        weather_keywords = {
            "雨": "雨天", "雪": "雪天", "风": "有风", "云": "多云",
            "晴": "晴天", "阴": "阴天"
        }
        
        time = "时间不明"
        weather = ""
        
        for keyword, desc in time_keywords.items():
            if keyword in content:
                time = desc
                break
        
        for keyword, desc in weather_keywords.items():
            if keyword in content:
                weather = desc
                break
        
        return f"{time}，{weather}" if weather else time
    
    def _get_style_description(self, style: ImageStyle) -> str:
        """获取艺术风格描述"""
        style_map = {
            ImageStyle.INK_WASH: "水墨画",
            ImageStyle.GONGBI: "工笔画",
            ImageStyle.OIL_PAINTING: "油画",
            ImageStyle.MODERN_ILLUSTRATION: "现代插画",
            ImageStyle.WATERCOLOR: "水彩画"
        }
        return style_map.get(style, "中国画")
    
    def _format_knowledge_points(
        self,
        knowledge_points: List[str],
        analysis: Dict[str, Any]
    ) -> str:
        """格式化知识点描述"""
        descriptions = []
        for kp in knowledge_points:
            if ":" in kp:
                kp_type, kp_value = kp.split(":", 1)
                if kp_type == "意象" and kp_value in analysis.get("visual_elements", {}):
                    descriptions.append(analysis["visual_elements"][kp_value])
                elif kp_type == "情感":
                    descriptions.append(f"强调{kp_value}的情感表达")
                else:
                    descriptions.append(kp_value)
            else:
                descriptions.append(kp)
        
        return "；".join(descriptions)
```

**两阶段方案的优势：**

1. **更准确的意境理解**: 使用AI深度分析诗词，而不是简单的关键词匹配
2. **边界条件处理**: 当AI不可用或分析失败时，自动降级到规则引擎
3. **可扩展性**: 规则库可以持续扩充，AI模型可以升级
4. **用户可控**: 用户可以选择是否使用AI分析（通过API密钥配置）
5. **成本优化**: 可以缓存分析结果，避免重复分析相同诗词



## 错误处理

### 错误类型与处理策略

#### 1. API密钥错误
- **错误**: 用户未配置或配置了无效的API密钥
- **处理**: 返回明确的错误信息，引导用户配置API密钥
- **状态码**: 400 Bad Request

#### 2. 服务商调用失败
- **错误**: AI服务商API调用失败（网络错误、配额超限等）
- **处理**: 
  - 自动重试（最多3次，间隔递增）
  - 记录详细错误日志
  - 通过WebSocket通知用户
- **状态码**: 502 Bad Gateway

#### 3. 内容审核失败
- **错误**: 生成的图像包含不适当内容
- **处理**: 
  - 拒绝保存图像
  - 记录审核日志
  - 通知用户并建议修改提示词
- **状态码**: 400 Bad Request

#### 4. 任务超时
- **错误**: 图像生成任务超过时间限制
- **处理**: 
  - 标记任务为失败
  - 释放资源
  - 允许用户重试
- **状态码**: 504 Gateway Timeout

#### 5. 存储错误
- **错误**: 图像保存到数据库或文件系统失败
- **处理**: 
  - 回滚事务
  - 清理临时文件
  - 记录错误日志
- **状态码**: 500 Internal Server Error

### 错误响应格式

```json
{
  "error": {
    "code": "IMAGE_GENERATION_FAILED",
    "message": "图像生成失败",
    "details": "API调用超时，请稍后重试",
    "provider": "modelscope",
    "retry_allowed": true
  }
}
```

### 异常类定义

```python
class ImageGenerationException(Exception):
    """图像生成异常基类"""
    
    def __init__(
        self,
        message: str,
        code: str = "IMAGE_GENERATION_ERROR",
        provider: Optional[str] = None,
        retry_allowed: bool = True
    ):
        self.message = message
        self.code = code
        self.provider = provider
        self.retry_allowed = retry_allowed
        super().__init__(self.message)

class APIKeyNotFoundException(ImageGenerationException):
    """API密钥未找到异常"""
    
    def __init__(self, provider: str):
        super().__init__(
            message=f"未找到{provider}的有效API密钥，请先配置",
            code="API_KEY_NOT_FOUND",
            provider=provider,
            retry_allowed=False
        )

class ContentModerationException(ImageGenerationException):
    """内容审核异常"""
    
    def __init__(self, reason: str):
        super().__init__(
            message=f"图像内容审核未通过: {reason}",
            code="CONTENT_MODERATION_FAILED",
            retry_allowed=True
        )
```

## 测试策略

### 1. 单元测试

#### 1.1 提示词构建测试
```python
def test_prompt_builder_basic():
    """测试基础提示词构建"""
    builder = PromptBuilder()
    poetry = create_test_poetry()
    
    prompt = builder.build_prompt(
        poetry=poetry,
        generation_type=ImageGenerationType.TEACHER_TEACHING,
        style=ImageStyle.INK_WASH
    )
    
    assert "静夜思" in prompt
    assert "李白" in prompt
    assert "水墨画" in prompt

def test_prompt_builder_with_knowledge_fusion():
    """测试知识融合提示词构建"""
    builder = PromptBuilder()
    poetry = create_test_poetry()
    
    prompt = builder.build_prompt(
        poetry=poetry,
        generation_type=ImageGenerationType.KNOWLEDGE_FUSION,
        knowledge_points=["意象:月", "情感:思乡"],
        style=ImageStyle.INK_WASH
    )
    
    assert "月" in prompt
    assert "思乡" in prompt
```

#### 1.2 AI适配器测试
```python
def test_modelscope_adapter_generate_image(mocker):
    """测试魔搭适配器图像生成"""
    mock_response = mocker.Mock()
    mock_response.status_code = 200
    mock_response.json.return_value = {
        "output": {
            "results": [{"url": "https://example.com/image.jpg"}]
        }
    }
    
    mocker.patch('requests.post', return_value=mock_response)
    
    adapter = ModelScopeImageAdapter("test_api_key")
    result = adapter.generate_image("test prompt")
    
    assert result['image_url'] == "https://example.com/image.jpg"
```

### 2. 集成测试

#### 2.1 完整生成流程测试
```python
@pytest.mark.asyncio
async def test_complete_image_generation_flow(test_client, test_db, test_user):
    """测试完整的图像生成流程"""
    # 1. 创建诗词
    poetry = create_test_poetry(test_db, test_user)
    
    # 2. 配置API密钥
    api_key = create_test_api_key(test_db, test_user, "modelscope")
    
    # 3. 提交生成请求
    response = test_client.post(
        "/api/poetry-images/generate",
        json={
            "poetry_id": str(poetry.id),
            "generation_type": "teacher_teaching",
            "style": "ink_wash",
            "size": "1024x1024",
            "quality": "standard"
        },
        headers={"Authorization": f"Bearer {test_user.token}"}
    )
    
    assert response.status_code == 200
    task_id = response.json()['task_id']
    
    # 4. 等待任务完成（使用mock）
    await wait_for_task_completion(task_id)
    
    # 5. 验证图像记录
    image = test_db.query(PoetryImage).filter(
        PoetryImage.poetry_id == poetry.id
    ).first()
    
    assert image is not None
    assert image.image_url is not None
```

#### 2.2 图像再生成测试
```python
@pytest.mark.asyncio
async def test_image_regeneration(test_client, test_db, test_user):
    """测试图像再生成"""
    # 1. 创建原始图像
    original_image = create_test_image(test_db, test_user)
    
    # 2. 提交再生成请求
    response = test_client.post(
        f"/api/poetry-images/{original_image.id}/regenerate",
        json={
            "adjustment_instruction": "增加色彩饱和度",
            "style": "gongbi"
        },
        headers={"Authorization": f"Bearer {test_user.token}"}
    )
    
    assert response.status_code == 200
    task_id = response.json()['task_id']
    
    # 3. 等待任务完成
    await wait_for_task_completion(task_id)
    
    # 4. 验证版本关系
    new_image = test_db.query(PoetryImage).filter(
        PoetryImage.parent_image_id == original_image.id
    ).first()
    
    assert new_image is not None
    assert new_image.version == 2
    assert new_image.adjustment_instruction == "增加色彩饱和度"
```

### 3. 性能测试

#### 3.1 并发生成测试
```python
@pytest.mark.performance
async def test_concurrent_image_generation():
    """测试并发图像生成"""
    num_concurrent = 10
    
    tasks = [
        generate_image_async(user_id=f"user_{i}")
        for i in range(num_concurrent)
    ]
    
    start_time = time.time()
    results = await asyncio.gather(*tasks)
    duration = time.time() - start_time
    
    # 验证所有任务都成功
    assert all(r['status'] == 'success' for r in results)
    
    # 验证性能指标
    assert duration < 300  # 10个任务应在5分钟内完成
```

### 4. 端到端测试

#### 4.1 教师生成教学图像场景
```python
@pytest.mark.e2e
async def test_teacher_generates_teaching_image(browser):
    """测试教师生成教学图像的完整场景"""
    # 1. 教师登录
    await login_as_teacher(browser)
    
    # 2. 选择诗词
    await browser.goto("/poetry/list")
    await browser.click("text=静夜思")
    
    # 3. 点击生成意境图
    await browser.click("button:has-text('生成意境图')")
    
    # 4. 配置生成参数
    await browser.select_option("select[name='style']", "ink_wash")
    await browser.select_option("select[name='size']", "1024x1024")
    
    # 5. 提交生成
    await browser.click("button:has-text('开始生成')")
    
    # 6. 等待生成完成
    await browser.wait_for_selector("text=生成完成", timeout=120000)
    
    # 7. 验证图像显示
    image = await browser.query_selector("img.poetry-image")
    assert image is not None
```

## 数据流图

### 图像生成流程

```
用户请求
    │
    ├─> API接口 (POST /api/poetry-images/generate)
    │       │
    │       ├─> 验证用户权限
    │       ├─> 验证诗词存在
    │       ├─> 验证API密钥配置
    │       │
    │       ├─> 构建提示词 (PromptBuilder)
    │       │       │
    │       │       ├─> 提取诗词意象
    │       │       ├─> 分析情感氛围
    │       │       ├─> 获取朝代风格
    │       │       └─> 融合用户描述和知识点
    │       │
    │       ├─> 创建任务记录 (ImageGenerationTask)
    │       │
    │       └─> 提交Celery任务
    │               │
    │               └─> 返回任务ID
    │
    └─> Celery Worker
            │
            ├─> 更新任务状态为PROCESSING
            ├─> 通过WebSocket推送进度 (10%)
            │
            ├─> 获取并解密API密钥
            ├─> 选择AI服务适配器
            │
            ├─> 调用AI服务生成图像
            │       │
            │       ├─> ModelScope / Zhipu / OpenAI
            │       └─> 返回图像URL
            │
            ├─> 通过WebSocket推送进度 (70%)
            │
            ├─> 创建图像记录 (PoetryImage)
            ├─> 更新任务状态为COMPLETED
            │
            └─> 通过WebSocket推送完成通知 (100%)
                    │
                    └─> 前端显示图像
```

## 安全考虑

### 1. API密钥安全
- **加密存储**: 使用Fernet对称加密存储API密钥
- **访问控制**: 只有密钥所有者可以使用和管理密钥
- **密钥轮换**: 支持用户更新API密钥

### 2. 内容安全
- **提示词过滤**: 检查用户输入的描述，过滤敏感词汇
- **图像审核**: 对生成的图像进行内容安全检查
- **审计日志**: 记录所有图像生成请求和审核结果

### 3. 访问控制
- **权限验证**: 验证用户对诗词的访问权限
- **图像所有权**: 只有图像创建者可以删除或修改图像
- **分享控制**: 教师可以控制图像的分享范围

### 4. 速率限制
- **用户级限制**: 限制每个用户的图像生成频率
- **全局限制**: 限制系统整体的并发生成数量
- **配额管理**: 跟踪用户的API使用量

```python
from fastapi import Request
from rate_limits import RateLimiter

# 图像生成速率限制：每用户每小时10次
image_generation_limiter = RateLimiter(
    key_func=lambda request: f"image_gen:{request.state.user.id}",
    rate="10/hour"
)

@router.post("/generate")
@image_generation_limiter
async def generate_image(request: Request, ...):
    pass
```

### 5. 数据验证
- **输入验证**: 验证所有用户输入参数
- **文件大小限制**: 限制生成图像的尺寸和质量
- **SQL注入防护**: 使用参数化查询

## 性能优化

### 1. 缓存策略
- **提示词缓存**: 缓存相同诗词的提示词构建结果
- **图像缓存**: 缓存常用诗词的生成图像
- **Redis缓存**: 使用Redis缓存任务状态

```python
from redis_client import redis_client
import json

class PromptCache:
    """提示词缓存"""
    
    @staticmethod
    def get_cached_prompt(poetry_id: str, params_hash: str) -> Optional[str]:
        """获取缓存的提示词"""
        key = f"prompt:{poetry_id}:{params_hash}"
        cached = redis_client.get(key)
        return cached.decode() if cached else None
    
    @staticmethod
    def cache_prompt(poetry_id: str, params_hash: str, prompt: str, ttl: int = 3600):
        """缓存提示词"""
        key = f"prompt:{poetry_id}:{params_hash}"
        redis_client.setex(key, ttl, prompt)
```

### 2. 数据库优化
- **索引优化**: 为常用查询字段添加索引
- **查询优化**: 使用JOIN减少查询次数
- **连接池**: 配置合适的数据库连接池大小

```python
# 索引定义
Index('idx_poetry_images_user_poetry', 
      PoetryImage.user_id, PoetryImage.poetry_id)
Index('idx_poetry_images_type_created', 
      PoetryImage.generation_type, PoetryImage.created_at)
Index('idx_image_tasks_status', 
      ImageGenerationTask.status, ImageGenerationTask.created_at)
```

### 3. 异步处理
- **Celery队列**: 使用专门的队列处理图像生成任务
- **优先级队列**: 支持任务优先级设置
- **并发控制**: 限制同时执行的图像生成任务数量

```python
# Celery队列配置
celery_app.conf.task_routes = {
    'poetry_image_tasks.generate_poetry_image_task': {
        'queue': 'image_generation',
        'priority': 5
    }
}

celery_app.conf.worker_prefetch_multiplier = 1
celery_app.conf.worker_max_tasks_per_child = 100
```

### 4. 图像存储优化
- **CDN加速**: 使用CDN分发生成的图像
- **图像压缩**: 对生成的图像进行适当压缩
- **懒加载**: 前端使用图像懒加载技术

## 监控与日志

### 1. 关键指标监控
- **生成成功率**: 监控图像生成的成功率
- **平均生成时间**: 跟踪不同服务商的生成时间
- **错误率**: 监控各类错误的发生频率
- **API使用量**: 统计各服务商的API调用量

```python
from monitoring import metrics

# 记录图像生成指标
metrics.increment('image_generation.total')
metrics.increment(f'image_generation.{provider}.success')
metrics.timing(f'image_generation.{provider}.duration', duration)
```

### 2. 日志记录
- **请求日志**: 记录所有图像生成请求
- **错误日志**: 详细记录错误信息和堆栈
- **审计日志**: 记录敏感操作（删除、分享等）

```python
logger.info(
    f"Image generation started",
    extra={
        "user_id": str(user_id),
        "poetry_id": str(poetry_id),
        "provider": provider,
        "generation_type": generation_type
    }
)
```

### 3. 告警机制
- **失败率告警**: 当失败率超过阈值时告警
- **延迟告警**: 当生成时间过长时告警
- **配额告警**: 当API配额接近上限时告警

## 部署考虑

### 1. 环境配置
```bash
# .env 配置示例
# 图像生成配置
IMAGE_GENERATION_QUEUE=image_generation
IMAGE_GENERATION_CONCURRENCY=5
IMAGE_GENERATION_TIMEOUT=300

# 服务商配置
MODELSCOPE_API_ENDPOINT=https://dashscope.aliyuncs.com
ZHIPU_API_ENDPOINT=https://open.bigmodel.cn
OPENAI_API_ENDPOINT=https://api.openai.com

# 存储配置
IMAGE_STORAGE_PATH=uploads/poetry_images
IMAGE_CDN_URL=https://cdn.example.com
```

### 2. Celery Worker配置
```bash
# 启动图像生成专用worker
celery -A tasks worker \
    --queue=image_generation \
    --concurrency=5 \
    --loglevel=info \
    --max-tasks-per-child=100
```

### 3. 数据库迁移
```bash
# 创建迁移脚本
alembic revision --autogenerate -m "Add poetry image generation tables"

# 执行迁移
alembic upgrade head
```

## 前端展示设计

### 1. 图像生成界面

#### 1.1 生成参数配置面板

```vue
<template>
  <div class="image-generation-panel">
    <!-- 诗词信息展示 -->
    <div class="poetry-info">
      <h3>{{ poetry.title }}</h3>
      <p class="author">{{ poetry.author }} · {{ poetry.dynasty }}</p>
      <div class="content">{{ poetry.content }}</div>
    </div>
    
    <!-- 生成类型选择 -->
    <div class="generation-type">
      <label>生成类型</label>
      <el-radio-group v-model="params.generationType">
        <el-radio label="teacher_teaching">教学用图</el-radio>
        <el-radio label="student_creative">创意表达</el-radio>
        <el-radio label="knowledge_fusion">知识融合</el-radio>
      </el-radio-group>
    </div>
    
    <!-- 用户描述输入 -->
    <div class="user-description">
      <label>你的理解和想法（可选）</label>
      <el-input
        v-model="params.userDescription"
        type="textarea"
        :rows="3"
        placeholder="描述你对这首诗的理解，或者你希望图像呈现的特点..."
      />
      <p class="hint">💡 提示：你的描述会帮助AI更好地理解你的需求</p>
    </div>
    
    <!-- 知识点选择（知识融合模式） -->
    <div v-if="params.generationType === 'knowledge_fusion'" class="knowledge-points">
      <label>选择要融合的知识点</label>
      <el-checkbox-group v-model="params.knowledgePoints">
        <el-checkbox
          v-for="kp in availableKnowledgePoints"
          :key="kp.value"
          :label="kp.value"
        >
          {{ kp.label }}
        </el-checkbox>
      </el-checkbox-group>
    </div>
    
    <!-- 艺术风格选择 -->
    <div class="style-selection">
      <label>艺术风格</label>
      <div class="style-grid">
        <div
          v-for="style in styleOptions"
          :key="style.value"
          :class="['style-card', { active: params.style === style.value }]"
          @click="params.style = style.value"
        >
          <img :src="style.preview" :alt="style.label" />
          <span>{{ style.label }}</span>
        </div>
      </div>
    </div>
    
    <!-- 图像参数 -->
    <div class="image-params">
      <div class="param-item">
        <label>图像尺寸</label>
        <el-select v-model="params.size">
          <el-option label="方形 (1024×1024)" value="1024x1024" />
          <el-option label="横向 (1792×1024)" value="1792x1024" />
          <el-option label="纵向 (1024×1792)" value="1024x1792" />
        </el-select>
      </div>
      
      <div class="param-item">
        <label>图像质量</label>
        <el-select v-model="params.quality">
          <el-option label="标准" value="standard" />
          <el-option label="高清" value="hd" />
        </el-select>
      </div>
    </div>
    
    <!-- AI服务商选择 -->
    <div class="provider-selection">
      <label>AI服务商</label>
      <el-select v-model="params.provider" placeholder="选择服务商">
        <el-option
          v-for="provider in availableProviders"
          :key="provider.value"
          :label="provider.label"
          :value="provider.value"
          :disabled="!provider.configured"
        >
          <span>{{ provider.label }}</span>
          <span v-if="!provider.configured" class="not-configured">
            （未配置）
          </span>
        </el-option>
      </el-select>
      <el-link
        v-if="!hasConfiguredProvider"
        type="primary"
        @click="goToApiKeySettings"
      >
        去配置API密钥
      </el-link>
    </div>
    
    <!-- 生成按钮 -->
    <div class="actions">
      <el-button
        type="primary"
        size="large"
        :loading="generating"
        :disabled="!canGenerate"
        @click="handleGenerate"
      >
        {{ generating ? '生成中...' : '开始生成' }}
      </el-button>
    </div>
  </div>
</template>
```

#### 1.2 实时进度显示

```vue
<template>
  <div v-if="generationTask" class="generation-progress">
    <div class="progress-header">
      <h4>正在生成意境图像...</h4>
      <el-progress
        :percentage="generationTask.progress"
        :status="generationTask.status === 'failed' ? 'exception' : undefined"
      />
    </div>
    
    <div class="progress-steps">
      <div
        v-for="step in progressSteps"
        :key="step.key"
        :class="['step', { active: step.active, completed: step.completed }]"
      >
        <div class="step-icon">
          <i v-if="step.completed" class="el-icon-check" />
          <i v-else-if="step.active" class="el-icon-loading" />
          <i v-else class="el-icon-circle-check" />
        </div>
        <div class="step-content">
          <div class="step-title">{{ step.title }}</div>
          <div class="step-desc">{{ step.description }}</div>
        </div>
      </div>
    </div>
    
    <div v-if="generationTask.message" class="progress-message">
      {{ generationTask.message }}
    </div>
  </div>
</template>

<script>
export default {
  data() {
    return {
      progressSteps: [
        {
          key: 'analyzing',
          title: '分析诗词意境',
          description: '正在深度理解诗词的意象、情感和场景...',
          active: false,
          completed: false
        },
        {
          key: 'building_prompt',
          title: '构建图像提示词',
          description: '根据意境分析生成优化的图像描述...',
          active: false,
          completed: false
        },
        {
          key: 'generating',
          title: '生成图像',
          description: 'AI正在创作意境图像...',
          active: false,
          completed: false
        },
        {
          key: 'saving',
          title: '保存图像',
          description: '正在保存生成的图像...',
          active: false,
          completed: false
        }
      ]
    }
  },
  methods: {
    updateProgress(progress) {
      // 根据进度更新步骤状态
      if (progress < 30) {
        this.progressSteps[0].active = true
      } else if (progress < 50) {
        this.progressSteps[0].completed = true
        this.progressSteps[1].active = true
      } else if (progress < 90) {
        this.progressSteps[1].completed = true
        this.progressSteps[2].active = true
      } else {
        this.progressSteps[2].completed = true
        this.progressSteps[3].active = true
      }
    }
  }
}
</script>
```

### 2. 图像展示界面

#### 2.1 图像详情卡片

```vue
<template>
  <div class="poetry-image-card">
    <!-- 图像主体 -->
    <div class="image-container">
      <el-image
        :src="image.imageUrl"
        :preview-src-list="[image.imageUrl]"
        fit="cover"
        class="poetry-image"
      >
        <template #placeholder>
          <div class="image-loading">
            <i class="el-icon-loading" />
            <p>加载中...</p>
          </div>
        </template>
        <template #error>
          <div class="image-error">
            <i class="el-icon-picture-outline" />
            <p>图像加载失败</p>
          </div>
        </template>
      </el-image>
      
      <!-- 图像标签 -->
      <div class="image-tags">
        <el-tag size="small" :type="getTypeTagType(image.generationType)">
          {{ getTypeLabel(image.generationType) }}
        </el-tag>
        <el-tag size="small">{{ getStyleLabel(image.style) }}</el-tag>
        <el-tag v-if="image.version > 1" size="small" type="info">
          v{{ image.version }}
        </el-tag>
      </div>
    </div>
    
    <!-- 图像信息 -->
    <div class="image-info">
      <!-- 诗词信息 -->
      <div class="poetry-ref">
        <h4>{{ image.poetry.title }}</h4>
        <p>{{ image.poetry.author }} · {{ image.poetry.dynasty }}</p>
      </div>
      
      <!-- 生成信息 -->
      <div class="generation-info">
        <div class="info-item">
          <span class="label">生成时间：</span>
          <span class="value">{{ formatDate(image.createdAt) }}</span>
        </div>
        <div class="info-item">
          <span class="label">服务商：</span>
          <span class="value">{{ getProviderLabel(image.provider) }}</span>
        </div>
        <div v-if="image.generationTime" class="info-item">
          <span class="label">耗时：</span>
          <span class="value">{{ image.generationTime.toFixed(1) }}秒</span>
        </div>
      </div>
      
      <!-- 用户描述 -->
      <div v-if="image.userDescription" class="user-description">
        <p class="label">创作说明：</p>
        <p class="content">{{ image.userDescription }}</p>
      </div>
      
      <!-- 知识点标签 -->
      <div v-if="image.knowledgePoints && image.knowledgePoints.length" class="knowledge-points">
        <p class="label">融合知识点：</p>
        <div class="tags">
          <el-tag
            v-for="kp in image.knowledgePoints"
            :key="kp"
            size="small"
            type="success"
          >
            {{ kp }}
          </el-tag>
        </div>
      </div>
      
      <!-- 操作按钮 -->
      <div class="actions">
        <el-dropdown @command="handleRegenerateCommand">
          <el-button size="small" icon="el-icon-refresh">
            重新生成 <i class="el-icon-arrow-down el-icon--right" />
          </el-button>
          <template #dropdown>
            <el-dropdown-menu>
              <el-dropdown-item command="full">
                <i class="el-icon-refresh-right" />
                完全重新生成
              </el-dropdown-item>
              <el-dropdown-item command="refine">
                <i class="el-icon-edit-outline" />
                微调优化
              </el-dropdown-item>
              <el-dropdown-item command="inpaint">
                <i class="el-icon-brush" />
                局部重绘
              </el-dropdown-item>
            </el-dropdown-menu>
          </template>
        </el-dropdown>
        
        <el-button size="small" icon="el-icon-download" @click="handleDownload">
          下载
        </el-button>
        <el-button
          v-if="userRole === 'teacher'"
          size="small"
          icon="el-icon-share"
          @click="handleShare"
        >
          分享到班级
        </el-button>
        <el-button
          size="small"
          icon="el-icon-view"
          @click="showVersionHistory"
        >
          版本历史
        </el-button>
        <el-button
          size="small"
          type="danger"
          icon="el-icon-delete"
          @click="handleDelete"
        >
          删除
        </el-button>
      </div>
    </div>
  </div>
</template>
```

#### 2.2 图像画廊（列表视图）

```vue
<template>
  <div class="poetry-image-gallery">
    <!-- 筛选器 -->
    <div class="gallery-filters">
      <el-input
        v-model="filters.keyword"
        placeholder="搜索诗词标题或作者"
        prefix-icon="el-icon-search"
        clearable
        @change="handleSearch"
      />
      
      <el-select
        v-model="filters.generationType"
        placeholder="生成类型"
        clearable
      >
        <el-option label="全部" value="" />
        <el-option label="教学用图" value="teacher_teaching" />
        <el-option label="创意表达" value="student_creative" />
        <el-option label="知识融合" value="knowledge_fusion" />
      </el-select>
      
      <el-select v-model="filters.style" placeholder="艺术风格" clearable>
        <el-option label="全部" value="" />
        <el-option label="水墨画" value="ink_wash" />
        <el-option label="工笔画" value="gongbi" />
        <el-option label="油画" value="oil_painting" />
        <el-option label="现代插画" value="modern_illustration" />
        <el-option label="水彩画" value="watercolor" />
      </el-select>
      
      <el-date-picker
        v-model="filters.dateRange"
        type="daterange"
        range-separator="至"
        start-placeholder="开始日期"
        end-placeholder="结束日期"
      />
    </div>
    
    <!-- 图像网格 -->
    <div v-loading="loading" class="image-grid">
      <div
        v-for="image in images"
        :key="image.id"
        class="image-grid-item"
        @click="viewImageDetail(image)"
      >
        <div class="image-wrapper">
          <el-image :src="image.imageUrl" fit="cover" lazy />
          <div class="image-overlay">
            <div class="overlay-content">
              <h4>{{ image.poetry.title }}</h4>
              <p>{{ image.poetry.author }}</p>
            </div>
          </div>
        </div>
        <div class="image-meta">
          <el-tag size="mini">{{ getStyleLabel(image.style) }}</el-tag>
          <span class="date">{{ formatDate(image.createdAt) }}</span>
        </div>
      </div>
    </div>
    
    <!-- 分页 -->
    <div class="pagination">
      <el-pagination
        :current-page="pagination.page"
        :page-size="pagination.pageSize"
        :total="pagination.total"
        layout="total, prev, pager, next, jumper"
        @current-change="handlePageChange"
      />
    </div>
    
    <!-- 空状态 -->
    <el-empty
      v-if="!loading && images.length === 0"
      description="还没有生成任何意境图像"
    >
      <el-button type="primary" @click="goToPoetryList">
        去生成第一张图像
      </el-button>
    </el-empty>
  </div>
</template>
```

#### 2.3 图像微调对话框

```vue
<template>
  <el-dialog
    title="微调图像"
    :visible.sync="visible"
    width="600px"
    class="refine-dialog"
  >
    <div class="refine-content">
      <!-- 原图预览 -->
      <div class="original-preview">
        <p class="label">原图预览</p>
        <el-image :src="originalImage.imageUrl" fit="contain" />
      </div>
      
      <!-- 微调类型选择 -->
      <div class="refinement-type">
        <label>微调类型</label>
        <el-radio-group v-model="refinementParams.type">
          <el-radio label="adjust_color">
            <i class="el-icon-picture" />
            调整色彩
          </el-radio>
          <el-radio label="adjust_composition">
            <i class="el-icon-crop" />
            调整构图
          </el-radio>
          <el-radio label="adjust_detail">
            <i class="el-icon-zoom-in" />
            调整细节
          </el-radio>
          <el-radio label="adjust_lighting">
            <i class="el-icon-sunny" />
            调整光影
          </el-radio>
          <el-radio label="adjust_atmosphere">
            <i class="el-icon-cloudy" />
            调整氛围
          </el-radio>
        </el-radio-group>
      </div>
      
      <!-- 微调指令 -->
      <div class="refinement-instruction">
        <label>微调说明</label>
        <el-input
          v-model="refinementParams.instruction"
          type="textarea"
          :rows="3"
          placeholder="描述你希望如何调整图像，例如：让月光更明亮一些，增加画面的温暖感..."
        />
      </div>
      
      <!-- 微调强度 -->
      <div class="refinement-strength">
        <label>微调强度</label>
        <el-slider
          v-model="refinementParams.strength"
          :min="0"
          :max="100"
          :step="10"
          show-stops
        />
        <div class="strength-labels">
          <span>轻微</span>
          <span>适中</span>
          <span>明显</span>
        </div>
      </div>
      
      <!-- 提示 -->
      <el-alert
        type="info"
        :closable="false"
        show-icon
      >
        <template #title>
          微调模式会保持原图的整体风格和构图，只进行细微调整
        </template>
      </el-alert>
    </div>
    
    <template #footer>
      <el-button @click="visible = false">取消</el-button>
      <el-button
        type="primary"
        :loading="refining"
        @click="handleRefine"
      >
        开始微调
      </el-button>
    </template>
  </el-dialog>
</template>
```

#### 2.4 局部重绘对话框

```vue
<template>
  <el-dialog
    title="局部重绘"
    :visible.sync="visible"
    width="900px"
    fullscreen
    class="inpaint-dialog"
  >
    <div class="inpaint-content">
      <!-- 左侧：图像编辑区 -->
      <div class="edit-area">
        <div class="toolbar">
          <el-button-group>
            <el-button
              :type="tool === 'brush' ? 'primary' : ''"
              icon="el-icon-brush"
              @click="tool = 'brush'"
            >
              画笔
            </el-button>
            <el-button
              :type="tool === 'eraser' ? 'primary' : ''"
              icon="el-icon-delete"
              @click="tool = 'eraser'"
            >
              橡皮擦
            </el-button>
            <el-button
              :type="tool === 'rect' ? 'primary' : ''"
              icon="el-icon-crop"
              @click="tool = 'rect'"
            >
              矩形选区
            </el-button>
          </el-button-group>
          
          <div class="brush-size">
            <label>画笔大小</label>
            <el-slider
              v-model="brushSize"
              :min="5"
              :max="50"
              style="width: 150px"
            />
          </div>
          
          <el-button icon="el-icon-refresh-left" @click="clearMask">
            清除遮罩
          </el-button>
        </div>
        
        <!-- Canvas画布 -->
        <div class="canvas-container">
          <canvas
            ref="imageCanvas"
            class="image-canvas"
            @mousedown="startDrawing"
            @mousemove="draw"
            @mouseup="stopDrawing"
            @mouseleave="stopDrawing"
          />
          <canvas
            ref="maskCanvas"
            class="mask-canvas"
            @mousedown="startDrawing"
            @mousemove="draw"
            @mouseup="stopDrawing"
            @mouseleave="stopDrawing"
          />
        </div>
        
        <div class="canvas-hint">
          <el-alert type="info" :closable="false">
            使用画笔或矩形工具标记需要重绘的区域（红色区域）
          </el-alert>
        </div>
      </div>
      
      <!-- 右侧：重绘参数 -->
      <div class="params-area">
        <div class="param-section">
          <h4>重绘说明</h4>
          <el-input
            v-model="inpaintParams.instruction"
            type="textarea"
            :rows="5"
            placeholder="描述你希望在标记区域生成什么内容，例如：将这个区域的山改为更高耸的山峰，增加云雾缭绕的效果..."
          />
        </div>
        
        <div class="param-section">
          <h4>遮罩预览</h4>
          <div class="mask-preview">
            <canvas ref="maskPreview" />
          </div>
          <p class="hint">红色区域将被重绘</p>
        </div>
        
        <div class="param-section">
          <h4>重绘强度</h4>
          <el-slider
            v-model="inpaintParams.strength"
            :min="0"
            :max="100"
            show-stops
          />
          <div class="strength-labels">
            <span>保守（更接近原图）</span>
            <span>激进（更多变化）</span>
          </div>
        </div>
        
        <el-alert
          type="warning"
          :closable="false"
          show-icon
        >
          <template #title>
            局部重绘会保持未标记区域不变，只重绘标记的区域
          </template>
        </el-alert>
      </div>
    </div>
    
    <template #footer>
      <el-button @click="visible = false">取消</el-button>
      <el-button
        type="primary"
        :loading="inpainting"
        :disabled="!hasMask"
        @click="handleInpaint"
      >
        开始重绘
      </el-button>
    </template>
  </el-dialog>
</template>

<script>
export default {
  data() {
    return {
      tool: 'brush',
      brushSize: 20,
      isDrawing: false,
      maskData: null,
      inpaintParams: {
        instruction: '',
        strength: 70
      }
    }
  },
  computed: {
    hasMask() {
      return this.maskData && this.maskData.length > 0
    }
  },
  methods: {
    startDrawing(e) {
      this.isDrawing = true
      const canvas = this.$refs.maskCanvas
      const ctx = canvas.getContext('2d')
      const rect = canvas.getBoundingClientRect()
      const x = e.clientX - rect.left
      const y = e.clientY - rect.top
      
      ctx.beginPath()
      ctx.moveTo(x, y)
    },
    
    draw(e) {
      if (!this.isDrawing) return
      
      const canvas = this.$refs.maskCanvas
      const ctx = canvas.getContext('2d')
      const rect = canvas.getBoundingClientRect()
      const x = e.clientX - rect.left
      const y = e.clientY - rect.top
      
      if (this.tool === 'brush') {
        ctx.globalCompositeOperation = 'source-over'
        ctx.strokeStyle = 'rgba(255, 0, 0, 0.5)'
        ctx.lineWidth = this.brushSize
        ctx.lineCap = 'round'
        ctx.lineTo(x, y)
        ctx.stroke()
      } else if (this.tool === 'eraser') {
        ctx.globalCompositeOperation = 'destination-out'
        ctx.lineWidth = this.brushSize
        ctx.lineCap = 'round'
        ctx.lineTo(x, y)
        ctx.stroke()
      }
      
      this.updateMaskPreview()
    },
    
    stopDrawing() {
      this.isDrawing = false
      this.captureMaskData()
    },
    
    clearMask() {
      const canvas = this.$refs.maskCanvas
      const ctx = canvas.getContext('2d')
      ctx.clearRect(0, 0, canvas.width, canvas.height)
      this.maskData = null
      this.updateMaskPreview()
    },
    
    captureMaskData() {
      const canvas = this.$refs.maskCanvas
      this.maskData = canvas.toDataURL('image/png')
    },
    
    updateMaskPreview() {
      const sourceCanvas = this.$refs.maskCanvas
      const previewCanvas = this.$refs.maskPreview
      const ctx = previewCanvas.getContext('2d')
      
      // 缩小显示
      const scale = 0.3
      previewCanvas.width = sourceCanvas.width * scale
      previewCanvas.height = sourceCanvas.height * scale
      
      ctx.drawImage(
        sourceCanvas,
        0, 0,
        sourceCanvas.width, sourceCanvas.height,
        0, 0,
        previewCanvas.width, previewCanvas.height
      )
    },
    
    async handleInpaint() {
      if (!this.hasMask) {
        this.$message.warning('请先标记需要重绘的区域')
        return
      }
      
      if (!this.inpaintParams.instruction) {
        this.$message.warning('请描述重绘内容')
        return
      }
      
      this.inpainting = true
      
      try {
        const response = await this.$api.inpaintImage(this.originalImage.id, {
          mask_data: this.maskData,
          inpaint_instruction: this.inpaintParams.instruction,
          strength: this.inpaintParams.strength / 100
        })
        
        this.$message.success('局部重绘任务已创建')
        this.visible = false
        this.$emit('inpaint-started', response.task_id)
      } catch (error) {
        this.$message.error('创建重绘任务失败：' + error.message)
      } finally {
        this.inpainting = false
      }
    }
  }
}
</script>
```

#### 2.5 版本历史对比

```vue
<template>
  <el-dialog
    title="图像版本历史"
    :visible.sync="visible"
    width="80%"
    class="version-history-dialog"
  >
    <div class="version-timeline">
      <div
        v-for="(version, index) in versions"
        :key="version.id"
        class="version-item"
      >
        <div class="version-number">
          <span>v{{ version.version }}</span>
          <el-tag v-if="index === 0" size="mini" type="success">
            当前版本
          </el-tag>
          <el-tag
            v-if="version.regenerationMode"
            size="mini"
            :type="getModeTagType(version.regenerationMode)"
          >
            {{ getModeLabel(version.regenerationMode) }}
          </el-tag>
        </div>
        
        <div class="version-content">
          <div class="version-image">
            <el-image :src="version.imageUrl" fit="cover" />
          </div>
          
          <div class="version-info">
            <div class="info-row">
              <span class="label">生成时间：</span>
              <span>{{ formatDateTime(version.createdAt) }}</span>
            </div>
            
            <div v-if="version.adjustmentInstruction" class="info-row">
              <span class="label">调整说明：</span>
              <span>{{ version.adjustmentInstruction }}</span>
            </div>
            
            <div v-if="version.refinementType" class="info-row">
              <span class="label">微调类型：</span>
              <span>{{ getRefinementTypeLabel(version.refinementType) }}</span>
            </div>
            
            <div v-if="version.refinementStrength" class="info-row">
              <span class="label">微调强度：</span>
              <el-progress
                :percentage="version.refinementStrength * 100"
                :show-text="false"
                style="width: 100px"
              />
            </div>
            
            <div class="info-row">
              <span class="label">风格：</span>
              <span>{{ getStyleLabel(version.style) }}</span>
            </div>
            
            <div class="version-actions">
              <el-button
                v-if="index !== 0"
                size="small"
                @click="restoreVersion(version)"
              >
                恢复此版本
              </el-button>
              <el-button size="small" @click="downloadVersion(version)">
                下载
              </el-button>
              <el-button
                size="small"
                @click="compareVersions(version, versions[0])"
              >
                与当前版本对比
              </el-button>
            </div>
          </div>
        </div>
      </div>
    </div>
  </el-dialog>
</template>

<script>
export default {
  methods: {
    getModeLabel(mode) {
      const labels = {
        full: '完全重生成',
        refine: '微调',
        inpaint: '局部重绘'
      }
      return labels[mode] || mode
    },
    
    getModeTagType(mode) {
      const types = {
        full: 'primary',
        refine: 'success',
        inpaint: 'warning'
      }
      return types[mode] || 'info'
    },
    
    getRefinementTypeLabel(type) {
      const labels = {
        adjust_color: '色彩调整',
        adjust_composition: '构图调整',
        adjust_detail: '细节调整',
        adjust_lighting: '光影调整',
        adjust_atmosphere: '氛围调整'
      }
      return labels[type] || type
    }
  }
}
</script>
```

### 3. WebSocket实时通信集成

```javascript
// composables/useImageGeneration.js
import { ref, onMounted, onUnmounted } from 'vue'
import { ElNotification } from 'element-plus'

export function useImageGeneration() {
  const ws = ref(null)
  const generationTasks = ref(new Map())
  
  const connectWebSocket = () => {
    const token = localStorage.getItem('token')
    const wsUrl = `${import.meta.env.VITE_WS_URL}/ws?token=${token}`
    
    ws.value = new WebSocket(wsUrl)
    
    ws.value.onopen = () => {
      console.log('WebSocket connected')
    }
    
    ws.value.onmessage = (event) => {
      const message = JSON.parse(event.data)
      handleWebSocketMessage(message)
    }
    
    ws.value.onerror = (error) => {
      console.error('WebSocket error:', error)
    }
    
    ws.value.onclose = () => {
      console.log('WebSocket disconnected')
      // 重连逻辑
      setTimeout(connectWebSocket, 3000)
    }
  }
  
  const handleWebSocketMessage = (message) => {
    const { type, task_id, progress, image_url, error } = message
    
    switch (type) {
      case 'image_generation_started':
        generationTasks.value.set(task_id, {
          status: 'processing',
          progress: progress || 0
        })
        break
        
      case 'image_generation_progress':
        const task = generationTasks.value.get(task_id)
        if (task) {
          task.progress = progress
          task.message = message.message
        }
        break
        
      case 'image_generation_completed':
        generationTasks.value.set(task_id, {
          status: 'completed',
          progress: 100,
          imageUrl: image_url,
          imageId: message.image_id
        })
        
        ElNotification({
          title: '生成成功',
          message: '诗词意境图像已生成完成',
          type: 'success',
          duration: 5000
        })
        break
        
      case 'image_generation_failed':
        generationTasks.value.set(task_id, {
          status: 'failed',
          progress: 0,
          error: error
        })
        
        ElNotification({
          title: '生成失败',
          message: error || '图像生成失败，请重试',
          type: 'error',
          duration: 5000
        })
        break
    }
  }
  
  onMounted(() => {
    connectWebSocket()
  })
  
  onUnmounted(() => {
    if (ws.value) {
      ws.value.close()
    }
  })
  
  return {
    generationTasks,
    connectWebSocket
  }
}
```

### 4. 响应式设计

```scss
// 移动端适配
@media (max-width: 768px) {
  .image-grid {
    grid-template-columns: repeat(2, 1fr);
    gap: 10px;
  }
  
  .poetry-image-card {
    .image-info {
      padding: 12px;
    }
    
    .actions {
      flex-direction: column;
      
      .el-button {
        width: 100%;
        margin: 5px 0;
      }
    }
  }
  
  .generation-progress {
    .progress-steps {
      .step {
        flex-direction: column;
        text-align: center;
      }
    }
  }
}

// 平板适配
@media (min-width: 769px) and (max-width: 1024px) {
  .image-grid {
    grid-template-columns: repeat(3, 1fr);
  }
}

// 桌面端
@media (min-width: 1025px) {
  .image-grid {
    grid-template-columns: repeat(4, 1fr);
  }
}
```

## 多次微调与迭代优化

### 迭代优化流程

系统支持基于同一张原图进行多次微调和局部重绘，形成完整的版本链：

```
原图 (v1)
  │
  ├─> 微调色彩 (v2)
  │     │
  │     └─> 局部重绘山峰 (v3)
  │           │
  │           └─> 微调光影 (v4)
  │
  └─> 完全重生成 (v2')
        │
        └─> 微调构图 (v3')
```

### 版本管理策略

1. **版本号递增**: 每次操作都会创建新版本，版本号自动递增
2. **父子关系**: 通过 `parent_image_id` 维护版本树结构
3. **操作记录**: 记录每次操作的类型、参数和指令
4. **版本对比**: 支持任意两个版本之间的对比查看

### 微调技术实现

#### 1. 基于提示词的微调

对于不支持图像编辑API的服务商（如魔搭、智谱），通过优化提示词实现微调效果：

```python
def build_refinement_prompt(
    original_prompt: str,
    refinement_type: RefinementType,
    refinement_instruction: str,
    strength: float
) -> str:
    """构建微调提示词"""
    
    strength_desc = {
        0.3: "轻微地",
        0.5: "适度地",
        0.7: "明显地",
        0.9: "大幅度地"
    }
    
    type_templates = {
        RefinementType.ADJUST_COLOR: "在保持原图构图和内容的基础上，{strength}调整色彩：{instruction}",
        RefinementType.ADJUST_COMPOSITION: "在保持原图主要元素的基础上，{strength}调整构图：{instruction}",
        RefinementType.ADJUST_DETAIL: "在保持原图整体风格的基础上，{strength}优化细节：{instruction}",
        RefinementType.ADJUST_LIGHTING: "在保持原图内容的基础上，{strength}调整光影效果：{instruction}",
        RefinementType.ADJUST_ATMOSPHERE: "在保持原图场景的基础上，{strength}调整氛围：{instruction}"
    }
    
    # 找到最接近的强度描述
    strength_key = min(strength_desc.keys(), key=lambda x: abs(x - strength))
    strength_text = strength_desc[strength_key]
    
    template = type_templates.get(refinement_type, "")
    refinement_text = template.format(
        strength=strength_text,
        instruction=refinement_instruction
    )
    
    # 组合原始提示词和微调指令
    final_prompt = f"""
基于以下原始图像描述进行微调：

原始描述：
{original_prompt}

微调要求：
{refinement_text}

重要：保持原图的整体风格、主要元素和意境，只进行指定的微调。
"""
    
    return final_prompt
```

#### 2. 基于图像编辑API的微调

对于支持图像编辑的服务商（如OpenAI DALL-E 2），直接使用编辑API：

```python
async def refine_with_edit_api(
    adapter: AIServiceAdapter,
    original_image_url: str,
    refinement_instruction: str
) -> Dict[str, Any]:
    """使用图像编辑API进行微调"""
    
    if hasattr(adapter, 'edit_image'):
        # 使用编辑API
        return adapter.edit_image(
            image_url=original_image_url,
            prompt=refinement_instruction
        )
    elif hasattr(adapter, 'create_variation'):
        # 使用变体API（适合不需要具体指令的微调）
        return adapter.create_variation(
            image_url=original_image_url
        )
    else:
        # 降级到基于提示词的方案
        raise NotImplementedError("Adapter does not support image editing")
```

### 局部重绘技术实现

#### 1. 遮罩生成

前端Canvas绘制遮罩，后端处理：

```python
def process_inpaint_mask(
    mask_data: str,
    original_image_url: str
) -> Tuple[str, Dict]:
    """
    处理局部重绘遮罩
    
    Args:
        mask_data: base64编码的遮罩图像
        original_image_url: 原始图像URL
        
    Returns:
        (mask_url, coordinates)
    """
    import base64
    from PIL import Image
    from io import BytesIO
    
    # 解码遮罩数据
    mask_bytes = base64.b64decode(mask_data.split(',')[1])
    mask_image = Image.open(BytesIO(mask_bytes))
    
    # 转换为黑白遮罩（白色=重绘区域，黑色=保留区域）
    mask_image = mask_image.convert('L')
    
    # 计算遮罩边界
    bbox = mask_image.getbbox()
    coordinates = {
        'x': bbox[0],
        'y': bbox[1],
        'width': bbox[2] - bbox[0],
        'height': bbox[3] - bbox[1]
    }
    
    # 保存遮罩图像
    mask_path = f"uploads/masks/{uuid.uuid4()}.png"
    mask_image.save(mask_path)
    
    return mask_path, coordinates
```

#### 2. 局部重绘调用

```python
async def inpaint_with_api(
    adapter: AIServiceAdapter,
    original_image_url: str,
    mask_url: str,
    inpaint_instruction: str
) -> Dict[str, Any]:
    """使用局部重绘API"""
    
    if hasattr(adapter, 'edit_image'):
        # OpenAI DALL-E 2支持遮罩编辑
        return adapter.edit_image(
            image_url=original_image_url,
            mask_url=mask_url,
            prompt=inpaint_instruction
        )
    else:
        # 其他服务商：下载原图，合成遮罩区域，重新生成
        return await inpaint_with_composition(
            adapter,
            original_image_url,
            mask_url,
            inpaint_instruction
        )
```

### 性能优化

1. **图像缓存**: 缓存原图和中间版本，避免重复下载
2. **异步处理**: 所有微调和重绘操作都通过Celery异步执行
3. **版本限制**: 限制单个原图的最大版本数（如20个），超过后提示用户
4. **存储优化**: 定期清理长期未使用的历史版本

### 用户体验优化

1. **实时预览**: 在微调前提供参数预览（如色彩调整的预览）
2. **撤销重做**: 支持快速切换到任意历史版本
3. **对比视图**: 并排对比不同版本的差异
4. **智能建议**: 根据用户的微调历史，推荐可能的优化方向

## 未来扩展

### 1. AI辅助微调建议
- 分析图像质量，自动推荐微调方向
- 基于用户历史偏好，智能建议参数

### 2. 批量生成与微调
- 支持教师批量为多首诗词生成意境图
- 批量应用相同的微调参数

### 3. 图像风格迁移
- 支持将生成的图像转换为不同艺术风格
- 集成风格迁移模型

### 4. 社区分享与学习
- 建立图像分享社区
- 用户可以学习他人的微调技巧
- 支持点赞、评论和收藏

### 5. 高级编辑功能
- 集成更多图像编辑工具（裁剪、旋转、滤镜）
- 支持图层管理
- 文字添加和标注

## 总结

本设计文档详细描述了诗词意境图像生成功能的完整架构，包括数据模型、API接口、核心服务、异步任务、错误处理、测试策略、安全考虑和性能优化等方面。设计充分利用了现有系统的架构（Celery、WebSocket、API密钥管理），确保了功能的可扩展性和可维护性。

关键设计决策：
1. **适配器模式**: 支持多个AI服务商，便于扩展和切换
2. **异步处理**: 使用Celery处理耗时的图像生成任务
3. **实时通信**: 通过WebSocket推送任务进度，提升用户体验
4. **版本管理**: 支持图像再生成和版本历史
5. **知识融合**: 将诗词知识点可视化，增强教学效果

该设计为后续的实现提供了清晰的指导，确保功能能够高效、安全、可靠地运行。
