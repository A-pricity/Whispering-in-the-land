"""
Pydantic数据模型（请求/响应模式）
"""
from pydantic import BaseModel, EmailStr, Field, validator
from typing import Optional, List, Dict, Any
from datetime import datetime
from uuid import UUID

from models import UserRole, MembershipStatus, GradeLevel, QuestionType, TaskStatus


# ============ 认证相关模式 ============

class UserRegister(BaseModel):
    """用户注册请求"""
    username: str = Field(..., min_length=3, max_length=50, description="用户名")
    email: EmailStr = Field(..., description="邮箱")
    password: str = Field(..., min_length=6, max_length=100, description="密码")
    role: UserRole = Field(..., description="角色")
    
    @validator('username')
    def username_alphanumeric(cls, v):
        """验证用户名只包含字母、数字和下划线"""
        if not v.replace('_', '').isalnum():
            raise ValueError('用户名只能包含字母、数字和下划线')
        # 防止SQL注入和XSS
        from security_validators import InputValidator
        InputValidator.validate_safe_input(v, "用户名")
        return v
    
    @validator('password')
    def password_strength(cls, v):
        """验证密码强度"""
        if len(v) < 6:
            raise ValueError('密码长度至少6个字符')
        # 可以添加更多密码强度检查
        return v


class UserLogin(BaseModel):
    """用户登录请求"""
    username: str = Field(..., description="用户名")
    password: str = Field(..., description="密码")


class Token(BaseModel):
    """JWT令牌响应"""
    access_token: str = Field(..., description="访问令牌")
    token_type: str = Field(default="bearer", description="令牌类型")


class UserResponse(BaseModel):
    """用户信息响应"""
    id: UUID
    username: str
    email: str
    role: UserRole
    avatar_url: Optional[str] = None
    created_at: datetime
    
    class Config:
        from_attributes = True


class UserLoginResponse(BaseModel):
    """登录响应"""
    access_token: str
    token_type: str = "bearer"
    user: UserResponse


class PasswordChange(BaseModel):
    """修改密码请求"""
    old_password: str = Field(..., description="旧密码")
    new_password: str = Field(..., min_length=6, max_length=100, description="新密码")


class UserUpdate(BaseModel):
    """更新用户信息请求"""
    email: Optional[EmailStr] = None
    avatar_url: Optional[str] = None


# ============ 班级相关模式 ============

class ClassCreate(BaseModel):
    """创建班级请求"""
    name: str = Field(..., min_length=1, max_length=100, description="班级名称")
    description: Optional[str] = Field(None, max_length=500, description="班级描述")
    
    @validator('name', 'description')
    def validate_safe_text(cls, v):
        """验证文本安全性"""
        if v:
            from security_validators import InputValidator
            InputValidator.validate_safe_input(v, "班级信息")
            return InputValidator.sanitize_string(v, max_length=500)
        return v


class ClassResponse(BaseModel):
    """班级响应"""
    id: UUID
    name: str
    description: Optional[str]
    invite_code: str
    teacher_id: UUID
    created_at: datetime
    
    class Config:
        from_attributes = True


class ClassJoinRequest(BaseModel):
    """加入班级请求"""
    invite_code: str = Field(..., min_length=6, max_length=10, description="邀请码")


class ClassMembershipResponse(BaseModel):
    """班级成员关系响应"""
    id: UUID
    class_id: UUID
    student_id: UUID
    status: MembershipStatus
    joined_at: datetime
    approved_at: Optional[datetime]
    
    class Config:
        from_attributes = True


class PendingApplicationResponse(BaseModel):
    """待审核申请响应（包含学生信息）"""
    id: UUID
    class_id: UUID
    student_id: UUID
    student_username: str
    student_email: str
    status: MembershipStatus
    joined_at: datetime
    created_at: datetime
    approved_at: Optional[datetime]
    
    class Config:
        from_attributes = True


class PendingApplicationsResponse(BaseModel):
    """待审核申请列表响应"""
    applications: List[PendingApplicationResponse]


class StudentInClassResponse(BaseModel):
    """班级中的学生信息"""
    id: UUID
    username: str
    email: str
    quiz_count: int = 0
    avg_score: float = 0.0
    wrong_question_count: int = 0
    joined_at: datetime


class MembershipApprovalRequest(BaseModel):
    """审核加入申请请求"""
    membership_id: UUID = Field(..., description="成员关系ID")
    approved: bool = Field(..., description="是否批准")


# ============ API密钥相关模式 ============

class APIKeyCreate(BaseModel):
    """创建API密钥请求"""
    provider: str = Field(..., description="服务提供商")
    function_type: str = Field(..., description="功能类型")
    api_key: str = Field(..., description="API密钥")
    name: Optional[str] = Field(None, max_length=100, description="密钥名称")


class APIKeyResponse(BaseModel):
    """API密钥响应"""
    id: UUID
    provider: str
    function_type: str
    masked_key: str
    name: Optional[str]
    is_active: bool
    created_at: datetime
    
    class Config:
        from_attributes = True


# ============ 诗词相关模式 ============

class PoetryCreate(BaseModel):
    """创建诗词请求"""
    title: str = Field(..., max_length=200, description="标题")
    author: str = Field(..., max_length=100, description="作者")
    dynasty: Optional[str] = Field(None, max_length=50, description="朝代")
    content: str = Field(..., description="内容")
    translation: Optional[str] = Field(None, description="翻译")
    annotation: Optional[str] = Field(None, description="注释")
    grade_level: Optional[GradeLevel] = Field(None, description="学段")
    textbook_version: Optional[str] = Field(None, max_length=50, description="教材版本")
    semester: Optional[str] = Field(None, max_length=20, description="学期")
    unit: Optional[str] = Field(None, max_length=100, description="单元/课文位置")
    is_public: bool = Field(False, description="是否为公共诗词（仅管理员可设置）")
    
    @validator('title', 'author', 'dynasty', 'textbook_version')
    def validate_text_fields(cls, v):
        """验证文本字段安全性"""
        if v:
            from security_validators import InputValidator
            return InputValidator.sanitize_string(v, max_length=200)
        return v
    
    @validator('content', 'translation', 'annotation')
    def validate_long_text_fields(cls, v):
        """验证长文本字段"""
        if v:
            from security_validators import InputValidator
            # 检查XSS但不检查SQL注入（诗词内容可能包含特殊字符）
            if not InputValidator.check_xss(v):
                raise ValueError('内容包含非法字符')
            return InputValidator.sanitize_string(v, max_length=10000)
        return v


class PoetryUpdate(BaseModel):
    """更新诗词请求"""
    title: Optional[str] = Field(None, max_length=200)
    author: Optional[str] = Field(None, max_length=100)
    dynasty: Optional[str] = Field(None, max_length=50)
    content: Optional[str] = None
    translation: Optional[str] = None
    annotation: Optional[str] = None
    grade_level: Optional[GradeLevel] = None
    textbook_version: Optional[str] = Field(None, max_length=50)
    semester: Optional[str] = Field(None, max_length=20)
    unit: Optional[str] = Field(None, max_length=100)
    is_public: Optional[bool] = None


class PoetryResponse(BaseModel):
    """诗词响应"""
    id: UUID
    title: str
    author: str
    dynasty: Optional[str]
    content: str
    translation: Optional[str]
    annotation: Optional[str]
    grade_level: Optional[GradeLevel]
    textbook_version: Optional[str]
    semester: Optional[str]
    unit: Optional[str]
    is_public: bool
    user_id: UUID
    created_at: datetime
    updated_at: Optional[datetime]
    
    class Config:
        from_attributes = True


# ============ 教学材料相关模式 ============

class TeachingMaterialCreate(BaseModel):
    """创建教学材料请求"""
    poetry_id: UUID = Field(..., description="诗词ID")
    material_type: str = Field(..., description="材料类型")


class TeachingMaterialResponse(BaseModel):
    """教学材料响应"""
    id: UUID
    poetry_id: UUID
    material_type: str
    title: str
    content: str
    user_id: UUID
    created_at: datetime
    
    class Config:
        from_attributes = True


# ============ 练习题相关模式 ============

class ExerciseCreate(BaseModel):
    """创建练习题请求（批量生成）"""
    poetry_id: UUID = Field(..., description="诗词ID")
    question_types: list[QuestionType] = Field(..., description="题目类型列表")
    count: int = Field(..., ge=1, le=20, description="每种类型的题目数量")


class ExerciseSaveRequest(BaseModel):
    """保存单个练习题请求"""
    poetry_id: UUID = Field(..., description="诗词ID")
    question_type: str = Field(..., description="题目类型：choice, fill_blank, short_answer")
    question_text: str = Field(..., min_length=1, description="题目内容")
    options: Optional[dict] = Field(None, description="选项（选择题必需）")
    correct_answer: str = Field(..., min_length=1, description="正确答案")
    explanation: Optional[str] = Field(None, description="答案解析")
    difficulty: int = Field(default=3, ge=1, le=5, description="难度等级 1-5")
    
    @validator('question_type')
    def validate_question_type(cls, v):
        """验证题目类型"""
        valid_types = ['choice', 'fill_blank', 'short_answer']
        if v not in valid_types:
            raise ValueError(f'题目类型必须是: {", ".join(valid_types)}')
        return v
    
    @validator('options')
    def validate_options(cls, v, values):
        """验证选择题选项"""
        question_type = values.get('question_type')
        if question_type == 'choice':
            if not v or not isinstance(v, dict):
                raise ValueError('选择题必须提供选项')
            required_keys = ['A', 'B', 'C', 'D']
            if not all(key in v for key in required_keys):
                raise ValueError('选择题必须包含A、B、C、D四个选项')
        return v


class ExerciseResponse(BaseModel):
    """练习题响应"""
    id: UUID
    poetry_id: UUID
    question_type: QuestionType
    question_text: str
    options: Optional[dict]
    correct_answer: str
    explanation: Optional[str]
    difficulty: int
    created_at: datetime
    
    class Config:
        from_attributes = True


# ============ 测验相关模式 ============

class QuizQuestionCreate(BaseModel):
    """测验题目创建请求"""
    exercise_id: UUID = Field(..., description="练习题ID")
    poetry_id: Optional[UUID] = Field(None, description="关联诗词ID")
    source_exercise_id: Optional[UUID] = Field(None, description="来源练习题ID")
    order: int = Field(default=0, description="题目顺序")


class QuizCreate(BaseModel):
    """创建测验请求（增强版）"""
    title: str = Field(..., min_length=1, max_length=200, description="测验标题")
    description: Optional[str] = Field(None, max_length=1000, description="测验描述")
    quiz_type: str = Field(default="single", description="测验类型：single或comprehensive")
    poetry_ids: List[UUID] = Field(..., min_items=1, description="诗词ID列表")
    time_limit: Optional[int] = Field(None, ge=0, description="时间限制（分钟），0表示不限时")
    total_score: int = Field(default=100, ge=1, description="总分")
    pass_score: Optional[int] = Field(None, ge=0, description="及格分")
    questions: Optional[List[QuizQuestionCreate]] = Field(None, description="题目列表")
    class_id: Optional[UUID] = Field(None, description="班级ID（可选）")
    start_time: Optional[datetime] = Field(None, description="开始时间（可选）")
    end_time: Optional[datetime] = Field(None, description="结束时间（可选）")
    
    @validator('title', 'description')
    def validate_text_fields(cls, v):
        """验证文本字段安全性"""
        if v:
            from security_validators import InputValidator
            return InputValidator.sanitize_string(v, max_length=1000)
        return v
    
    @validator('quiz_type')
    def validate_quiz_type(cls, v):
        """验证测验类型"""
        if v not in ['single', 'comprehensive']:
            raise ValueError('测验类型必须是single或comprehensive')
        return v
    
    @validator('poetry_ids')
    def validate_poetry_ids(cls, v, values):
        """验证诗词ID数量"""
        quiz_type = values.get('quiz_type', 'single')
        if quiz_type == 'single' and len(v) != 1:
            raise ValueError('单首诗词测验只能选择一首诗词')
        elif quiz_type == 'comprehensive' and len(v) < 2:
            raise ValueError('综合测验至少需要选择两首诗词')
        return v
    
    @validator('pass_score')
    def validate_pass_score(cls, v, values):
        """验证及格分不超过总分"""
        total_score = values.get('total_score', 100)
        if v is not None and v > total_score:
            raise ValueError('及格分不能超过总分')
        return v


class QuizFromExercisesCreate(BaseModel):
    """从选定练习题创建测验请求（保留兼容性）"""
    title: str = Field(..., min_length=1, max_length=200, description="测验标题")
    description: Optional[str] = Field(None, max_length=1000, description="测验描述")
    poetry_id: UUID = Field(..., description="诗词ID")
    exercise_ids: List[UUID] = Field(..., min_items=1, max_items=50, description="练习题ID列表")
    time_limit: Optional[int] = Field(None, ge=1, description="时间限制（分钟）")
    
    @validator('title', 'description')
    def validate_text_fields(cls, v):
        """验证文本字段安全性"""
        if v:
            from security_validators import InputValidator
            return InputValidator.sanitize_string(v, max_length=1000)
        return v


class QuizImportCreate(BaseModel):
    """从文件导入练习题创建测验请求"""
    title: str = Field(..., min_length=1, max_length=200, description="测验标题")
    poetry_id: UUID = Field(..., description="诗词ID")
    time_limit: Optional[int] = Field(None, ge=1, description="时间限制（分钟）")


class QuizUpdate(BaseModel):
    """更新测验请求"""
    title: Optional[str] = Field(None, min_length=1, max_length=200, description="测验标题")
    description: Optional[str] = Field(None, max_length=1000, description="测验描述")
    quiz_type: Optional[str] = Field(None, description="测验类型：single或comprehensive")
    time_limit: Optional[int] = Field(None, ge=1, description="时间限制（分钟）")
    total_score: Optional[int] = Field(None, ge=1, description="总分")
    pass_score: Optional[int] = Field(None, ge=0, description="及格分")
    poetry_ids: Optional[List[UUID]] = Field(None, min_items=1, description="诗词ID列表")
    exercise_ids: Optional[List[UUID]] = Field(None, min_items=1, max_items=50, description="练习题ID列表")
    
    @validator('title', 'description')
    def validate_text_fields(cls, v):
        """验证文本字段安全性"""
        if v:
            from security_validators import InputValidator
            return InputValidator.sanitize_string(v, max_length=1000)
        return v
    
    @validator('quiz_type')
    def validate_quiz_type(cls, v):
        """验证测验类型"""
        if v is not None and v not in ['single', 'comprehensive']:
            raise ValueError('测验类型必须是single或comprehensive')
        return v


class PoetrySimpleResponse(BaseModel):
    """诗词简单响应（用于测验中）"""
    id: UUID
    title: str
    author: str
    dynasty: Optional[str] = None
    
    class Config:
        from_attributes = True


class QuizResponse(BaseModel):
    """测验响应"""
    id: UUID
    poetry_id: Optional[UUID] = None
    title: str
    description: Optional[str] = None
    quiz_type: str = "single"
    status: str = "draft"
    time_limit: Optional[int] = None
    total_score: int = 100
    pass_score: Optional[int] = None
    class_id: Optional[UUID] = None
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    published_at: Optional[datetime] = None
    questions: list[ExerciseResponse]
    poetries: Optional[List[PoetrySimpleResponse]] = None
    created_at: datetime
    
    class Config:
        from_attributes = True


class QuizListItemResponse(BaseModel):
    """测验列表项响应"""
    id: UUID
    poetry_id: Optional[UUID] = None
    title: str
    description: Optional[str] = None
    quiz_type: str = "single"
    status: str
    time_limit: Optional[int] = None
    total_score: int = 100
    pass_score: Optional[int] = None
    class_id: Optional[UUID] = None
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    question_count: int
    published_at: Optional[datetime] = None
    created_at: datetime
    
    class Config:
        from_attributes = True


class QuizAnswerSubmit(BaseModel):
    """提交答案请求"""
    question_id: UUID
    answer: str


class QuizSubmit(BaseModel):
    """提交测验请求"""
    answers: list[QuizAnswerSubmit]


class QuizResultResponse(BaseModel):
    """测验结果响应"""
    quiz_record_id: UUID
    score: float
    total_questions: int
    correct_count: int
    completed_at: datetime
    results: list[dict]


# ============ 错题本相关模式 ============

class WrongQuestionResponse(BaseModel):
    """错题响应"""
    id: UUID
    question_id: UUID
    question_text: str
    wrong_answer: str
    correct_answer: str
    ai_explanation: Optional[str]
    wrong_count: int
    is_mastered: bool
    created_at: datetime
    last_wrong_at: datetime
    
    class Config:
        from_attributes = True


class WrongQuestionMasteredUpdate(BaseModel):
    """标记错题为已掌握"""
    is_mastered: bool


# ============ 教学大纲相关模式 ============

class SyllabusResponse(BaseModel):
    """教学大纲响应"""
    id: UUID
    title: str
    file_type: str
    file_size: int
    analysis_status: TaskStatus
    analysis_result: Optional[dict]
    created_at: datetime
    
    class Config:
        from_attributes = True


class SyllabusDetailResponse(BaseModel):
    """教学大纲详情响应（包含提取的诗词）"""
    id: UUID
    title: str
    file_type: str
    file_size: int
    analysis_status: TaskStatus
    analysis_result: Optional[dict]
    original_content: Optional[str]
    created_at: datetime
    poetry_list: list[PoetryResponse] = []
    
    class Config:
        from_attributes = True


class SyllabusContentUpdate(BaseModel):
    """更新大纲内容请求"""
    original_content: str = Field(..., min_length=1, max_length=50000, description="大纲原始内容")
    
    @validator('original_content')
    def validate_content(cls, v):
        """验证内容安全性"""
        if v:
            from security_validators import InputValidator
            # 检查XSS但不检查SQL注入（大纲内容可能包含特殊字符）
            if not InputValidator.check_xss(v):
                raise ValueError('内容包含非法字符')
            return InputValidator.sanitize_string(v, max_length=50000)
        return v


class SyllabusAIChatRequest(BaseModel):
    """AI聊天请求"""
    message: str = Field(..., min_length=1, max_length=2000, description="用户消息")
    context: str = Field(default="syllabus", description="上下文类型")
    
    @validator('message')
    def validate_message(cls, v):
        """验证消息安全性"""
        if v:
            from security_validators import InputValidator
            InputValidator.validate_safe_input(v, "消息")
            return InputValidator.sanitize_string(v, max_length=2000)
        return v


class SyllabusAIChatResponse(BaseModel):
    """AI聊天响应"""
    response: str = Field(..., description="AI响应内容")
    provider: str = Field(..., description="使用的AI服务商")


# ============ 任务相关模式 ============

class TaskResponse(BaseModel):
    """任务响应"""
    id: UUID
    task_type: str
    status: TaskStatus
    progress: int
    result_data: Optional[dict]
    error_message: Optional[str]
    created_at: datetime
    completed_at: Optional[datetime]
    
    class Config:
        from_attributes = True


# ============ AI任务相关模式 ============

class AITaskResponse(BaseModel):
    """AI任务响应"""
    id: UUID
    task_type: str
    user_id: UUID
    status: TaskStatus
    progress: int
    input_data: dict
    result_data: Optional[dict]
    error_message: Optional[str]
    celery_task_id: Optional[str]
    created_at: datetime
    started_at: Optional[datetime]
    completed_at: Optional[datetime]
    
    class Config:
        from_attributes = True


class AITaskListResponse(BaseModel):
    """AI任务列表响应"""
    items: List[AITaskResponse]
    total: int
    page: int
    pages: int


# ============ 通用响应模式 ============

class MessageResponse(BaseModel):
    """通用消息响应"""
    message: str


class PaginatedResponse(BaseModel):
    """分页响应"""
    items: list
    total: int
    page: int
    page_size: int
    pages: int


# ============ 基础数据管理相关模式 ============

class GradeLevelDataCreate(BaseModel):
    """创建学段数据请求"""
    name: str = Field(..., max_length=50, description="学段名称（英文标识）")
    display_name: str = Field(..., max_length=100, description="学段显示名称")
    order: int = Field(..., ge=0, description="排序顺序")


class GradeLevelDataUpdate(BaseModel):
    """更新学段数据请求"""
    display_name: Optional[str] = Field(None, max_length=100, description="学段显示名称")
    order: Optional[int] = Field(None, ge=0, description="排序顺序")


class GradeLevelDataResponse(BaseModel):
    """学段数据响应"""
    id: UUID
    name: str
    display_name: str
    order: int
    created_at: datetime
    
    class Config:
        from_attributes = True


class TextbookVersionCreate(BaseModel):
    """创建教材版本请求"""
    name: str = Field(..., max_length=100, description="教材版本名称（英文标识）")
    display_name: str = Field(..., max_length=200, description="教材版本显示名称")
    publisher: Optional[str] = Field(None, max_length=200, description="出版社")


class TextbookVersionUpdate(BaseModel):
    """更新教材版本请求"""
    display_name: Optional[str] = Field(None, max_length=200, description="教材版本显示名称")
    publisher: Optional[str] = Field(None, max_length=200, description="出版社")


class TextbookVersionResponse(BaseModel):
    """教材版本响应"""
    id: UUID
    name: str
    display_name: str
    publisher: Optional[str]
    created_at: datetime
    
    class Config:
        from_attributes = True

# ============ 诗词图像生成相关模式 ============

class ImageGenerationRequest(BaseModel):
    """图像生成请求"""
    poetry_id: UUID = Field(..., description="诗词ID")
    generation_type: str = Field(..., description="生成类型")
    user_description: Optional[str] = Field(None, max_length=1000, description="用户描述")
    knowledge_points: Optional[List[str]] = Field(None, description="知识点列表")
    style: str = Field(default="ink_wash", description="艺术风格")
    size: str = Field(default="1024x1024", description="图像尺寸")
    quality: str = Field(default="standard", description="图像质量")
    provider: Optional[str] = Field(None, description="AI服务提供商")
    
    @validator('user_description')
    def validate_description(cls, v):
        """验证用户描述安全性"""
        if v:
            from security_validators import InputValidator
            InputValidator.validate_safe_input(v, "用户描述")
            return InputValidator.sanitize_string(v, max_length=1000)
        return v


class ImageRegenerationRequest(BaseModel):
    """图像再生成请求"""
    adjustment_instruction: str = Field(..., min_length=1, max_length=1000, description="调整指令")
    regeneration_mode: str = Field(default="full", description="再生成模式")
    style: Optional[str] = Field(None, description="新的艺术风格")
    size: Optional[str] = Field(None, description="新的图像尺寸")
    quality: Optional[str] = Field(None, description="新的图像质量")
    provider: Optional[str] = Field(None, description="AI服务提供商")
    
    @validator('adjustment_instruction')
    def validate_instruction(cls, v):
        """验证调整指令安全性"""
        from security_validators import InputValidator
        InputValidator.validate_safe_input(v, "调整指令")
        return InputValidator.sanitize_string(v, max_length=1000)


class ImageRefinementRequest(BaseModel):
    """图像微调请求"""
    refinement_type: str = Field(..., description="微调类型")
    refinement_instruction: str = Field(..., min_length=1, max_length=500, description="微调指令")
    strength: float = Field(default=0.7, ge=0.0, le=1.0, description="微调强度")
    
    @validator('refinement_instruction')
    def validate_instruction(cls, v):
        """验证微调指令安全性"""
        from security_validators import InputValidator
        InputValidator.validate_safe_input(v, "微调指令")
        return InputValidator.sanitize_string(v, max_length=500)


class ImageInpaintRequest(BaseModel):
    """图像局部重绘请求"""
    mask_data: str = Field(..., description="遮罩图像数据（base64）")
    inpaint_instruction: str = Field(..., min_length=1, max_length=500, description="重绘指令")
    mask_coordinates: Optional[Dict[str, Any]] = Field(None, description="遮罩区域坐标")
    
    @validator('inpaint_instruction')
    def validate_instruction(cls, v):
        """验证重绘指令安全性"""
        from security_validators import InputValidator
        InputValidator.validate_safe_input(v, "重绘指令")
        return InputValidator.sanitize_string(v, max_length=500)


class ImageUpdateRequest(BaseModel):
    """图像更新请求"""
    user_description: Optional[str] = Field(None, max_length=1000, description="创作说明")
    knowledge_points: Optional[List[str]] = Field(None, description="知识点标签")
    is_shared_to_class: Optional[bool] = Field(None, description="是否分享到班级")
    class_id: Optional[UUID] = Field(None, description="班级ID")
    is_public: Optional[bool] = Field(None, description="是否公开")
    
    @validator('user_description')
    def validate_description(cls, v):
        """验证创作说明安全性"""
        if v:
            from security_validators import InputValidator
            InputValidator.validate_safe_input(v, "创作说明")
            return InputValidator.sanitize_string(v, max_length=1000)
        return v


class BatchDeleteRequest(BaseModel):
    """批量删除请求"""
    image_ids: List[UUID] = Field(..., min_items=1, description="图像ID列表")
    delete_versions: bool = Field(default=False, description="是否同时删除所有子版本")


class ImageShareRequest(BaseModel):
    """图像分享请求"""
    class_id: UUID = Field(..., description="班级ID")
    description: Optional[str] = Field(None, max_length=500, description="分享说明")
    
    @validator('description')
    def validate_description(cls, v):
        """验证分享说明安全性"""
        if v:
            from security_validators import InputValidator
            InputValidator.validate_safe_input(v, "分享说明")
            return InputValidator.sanitize_string(v, max_length=500)
        return v


class PoetryImageResponse(BaseModel):
    """诗词图像响应"""
    id: UUID
    poetry_id: UUID
    user_id: UUID
    image_url: str
    generation_type: str
    prompt: str
    user_description: Optional[str]
    style: str
    size: str
    quality: str
    knowledge_points: Optional[List[str]]
    provider: str
    model_name: Optional[str]
    parent_image_id: Optional[UUID]
    version: int
    adjustment_instruction: Optional[str]
    regeneration_mode: Optional[str]
    refinement_type: Optional[str]
    refinement_strength: Optional[float]
    is_shared_to_class: bool
    class_id: Optional[UUID]
    is_public: bool
    generation_time: Optional[float]
    view_count: int
    is_approved: bool
    created_at: datetime
    updated_at: Optional[datetime]
    
    # 关联对象
    poetry: Optional[PoetryResponse] = None
    
    class Config:
        from_attributes = True
        use_enum_values = True  # 自动将枚举转换为值
        protected_namespaces = ()  # 允许使用 model_ 前缀的字段名


class ImageTaskResponse(BaseModel):
    """图像生成任务响应"""
    task_id: UUID
    poetry_id: UUID
    status: str
    progress: Optional[int] = None
    result_image_id: Optional[UUID] = None
    error_message: Optional[str] = None
    created_at: datetime
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    
    # 可选的关联信息
    poetry_title: Optional[str] = None


class ImageListResponse(BaseModel):
    """图像列表响应"""
    images: List[PoetryImageResponse]
    total: int
    page: int
    page_size: int


class TaskCreationResponse(BaseModel):
    """任务创建响应"""
    task_id: UUID
    status: str
    message: str