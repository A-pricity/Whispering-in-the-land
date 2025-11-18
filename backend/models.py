"""
数据库模型定义
"""
from sqlalchemy import Column, String, Integer, Float, Boolean, DateTime, Text, ForeignKey, JSON, Enum as SQLEnum
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from database import Base
import uuid
import enum


# 枚举类型定义
class UserRole(str, enum.Enum):
    """用户角色"""
    ADMIN = "admin"
    TEACHER = "teacher"
    STUDENT = "student"


class MembershipStatus(str, enum.Enum):
    """班级成员状态"""
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"


class GradeLevel(str, enum.Enum):
    """学段"""
    PRIMARY = "primary"
    MIDDLE = "middle"
    HIGH = "high"


class QuestionType(str, enum.Enum):
    """题目类型"""
    CHOICE = "choice"
    FILL_BLANK = "fill_blank"
    SHORT_ANSWER = "short_answer"


class TaskStatus(str, enum.Enum):
    """任务状态"""
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class ServiceProvider(str, enum.Enum):
    """AI服务提供商"""
    MODELSCOPE = "MODELSCOPE"
    ZHIPU = "ZHIPU"
    OPENAI = "OPENAI"


class FunctionType(str, enum.Enum):
    """AI功能类型"""
    TEXT_GENERATION = "TEXT_GENERATION"
    IMAGE_GENERATION = "IMAGE_GENERATION"
    SPEECH_SYNTHESIS = "SPEECH_SYNTHESIS"
    SPEECH_RECOGNITION = "SPEECH_RECOGNITION"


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


# 数据模型
class User(Base):
    """用户表"""
    __tablename__ = "users"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    username = Column(String(50), unique=True, nullable=False, index=True)
    email = Column(String(100), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    role = Column(SQLEnum(UserRole), nullable=False, default=UserRole.STUDENT, index=True)
    avatar_url = Column(String(255), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # 关系
    classes_taught = relationship("Class", back_populates="teacher", foreign_keys="Class.teacher_id")
    class_memberships = relationship("ClassMembership", back_populates="student")
    api_keys = relationship("APIKey", back_populates="user", cascade="all, delete-orphan")
    poetry = relationship("Poetry", back_populates="creator")
    syllabi = relationship("Syllabus", back_populates="creator")
    teaching_materials = relationship("TeachingMaterial", back_populates="creator")
    exercises = relationship("Exercise", back_populates="creator")
    quizzes = relationship("Quiz", back_populates="user")
    quiz_records = relationship("QuizRecord", back_populates="user")
    wrong_questions = relationship("WrongQuestion", back_populates="user")
    achievements = relationship("UserAchievement", back_populates="user")


class Class(Base):
    """班级表"""
    __tablename__ = "classes"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(100), nullable=False)
    description = Column(Text, nullable=True)
    invite_code = Column(String(10), unique=True, nullable=False, index=True)
    teacher_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # 关系
    teacher = relationship("User", back_populates="classes_taught", foreign_keys=[teacher_id])
    memberships = relationship("ClassMembership", back_populates="class_obj", cascade="all, delete-orphan")


class ClassMembership(Base):
    """班级成员关系表"""
    __tablename__ = "class_memberships"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    class_id = Column(UUID(as_uuid=True), ForeignKey("classes.id"), nullable=False, index=True)
    student_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    status = Column(SQLEnum(MembershipStatus), nullable=False, default=MembershipStatus.PENDING, index=True)
    joined_at = Column(DateTime(timezone=True), server_default=func.now())
    approved_at = Column(DateTime(timezone=True), nullable=True)
    
    # 关系
    class_obj = relationship("Class", back_populates="memberships")
    student = relationship("User", back_populates="class_memberships")


class APIKey(Base):
    """API密钥表"""
    __tablename__ = "api_keys"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    provider = Column(SQLEnum(ServiceProvider), nullable=False, index=True)
    function_type = Column(SQLEnum(FunctionType), nullable=False, index=True)
    encrypted_key = Column(Text, nullable=False)
    name = Column(String(100), nullable=True)
    is_active = Column(Boolean, default=False, index=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # 关系
    user = relationship("User", back_populates="api_keys")


class Syllabus(Base):
    """教学大纲表"""
    __tablename__ = "syllabi"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    title = Column(String(200), nullable=False)
    file_path = Column(String(500), nullable=False)
    file_type = Column(String(10), nullable=False)
    file_size = Column(Integer, nullable=False)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    analysis_status = Column(SQLEnum(TaskStatus), default=TaskStatus.PENDING)
    analysis_result = Column(JSON, nullable=True)
    original_content = Column(Text, nullable=True)  # 原始大纲内容
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # 关系
    creator = relationship("User", back_populates="syllabi")
    poetry = relationship("Poetry", back_populates="source_syllabus")


class Poetry(Base):
    """诗词表"""
    __tablename__ = "poetry"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    title = Column(String(200), nullable=False, index=True)
    author = Column(String(100), nullable=False)
    dynasty = Column(String(50), nullable=True)
    content = Column(Text, nullable=False)
    translation = Column(Text, nullable=True)
    annotation = Column(Text, nullable=True)
    grade_level = Column(SQLEnum(GradeLevel), nullable=True, index=True)
    textbook_version = Column(String(50), nullable=True)
    semester = Column(String(20), nullable=True)  # 学期：上册/下册
    unit = Column(String(100), nullable=True)  # 单元/课文位置
    is_public = Column(Boolean, default=False, index=True)  # 是否为公共诗词
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    source_syllabus_id = Column(UUID(as_uuid=True), ForeignKey("syllabi.id"), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # 关系
    creator = relationship("User", back_populates="poetry")
    source_syllabus = relationship("Syllabus", back_populates="poetry")
    teaching_materials = relationship("TeachingMaterial", back_populates="poetry", cascade="all, delete-orphan")
    exercises = relationship("Exercise", back_populates="poetry", cascade="all, delete-orphan")
    quizzes = relationship("Quiz", back_populates="poetry")
    quiz_associations = relationship("Quiz", secondary="quiz_poetry", back_populates="poetries", overlaps="quizzes")


class TeachingMaterial(Base):
    """教学材料表"""
    __tablename__ = "teaching_materials"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    poetry_id = Column(UUID(as_uuid=True), ForeignKey("poetry.id"), nullable=False, index=True)
    material_type = Column(String(50), nullable=False)  # appreciation, imagery_analysis, etc.
    title = Column(String(200), nullable=False)
    content = Column(Text, nullable=False)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # 关系
    poetry = relationship("Poetry", back_populates="teaching_materials")
    creator = relationship("User", back_populates="teaching_materials")


class Exercise(Base):
    """练习题表"""
    __tablename__ = "exercises"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    poetry_id = Column(UUID(as_uuid=True), ForeignKey("poetry.id"), nullable=False, index=True)
    question_type = Column(SQLEnum(QuestionType), nullable=False, index=True)
    question_text = Column(Text, nullable=False)
    options = Column(JSON, nullable=True)  # 选择题选项
    correct_answer = Column(Text, nullable=False)
    explanation = Column(Text, nullable=True)
    difficulty = Column(Integer, default=1)  # 1-5难度等级
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # 关系
    poetry = relationship("Poetry", back_populates="exercises")
    creator = relationship("User", back_populates="exercises")
    quiz_questions = relationship("QuizQuestion", foreign_keys="QuizQuestion.exercise_id", back_populates="exercise")
    wrong_questions = relationship("WrongQuestion", back_populates="question")


class CourseDesign(Base):
    """课程设计表"""
    __tablename__ = "course_designs"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    title = Column(String(200), nullable=False)
    grade_level = Column(SQLEnum(GradeLevel), nullable=False)
    theme = Column(String(200), nullable=False)
    requirements = Column(Text, nullable=True)
    content = Column(Text, nullable=False)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())


class Quiz(Base):
    """测验表"""
    __tablename__ = "quizzes"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    poetry_id = Column(UUID(as_uuid=True), ForeignKey("poetry.id"), nullable=True, index=True)  # 改为可选，综合测验不需要单一诗词
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    title = Column(String(200), nullable=False)
    description = Column(Text, nullable=True)  # 测验描述
    quiz_type = Column(String(20), nullable=False, default='single', index=True)  # 测验类型：single, comprehensive
    status = Column(String(20), nullable=False, default='draft', index=True)  # 测验状态：draft, published, archived
    time_limit = Column(Integer, nullable=True)  # 时间限制（分钟）
    total_score = Column(Integer, default=100)  # 总分
    pass_score = Column(Integer, nullable=True)  # 及格分
    class_id = Column(UUID(as_uuid=True), nullable=True, index=True)  # 班级ID（可选）
    start_time = Column(DateTime(timezone=True), nullable=True)  # 开始时间（可选）
    end_time = Column(DateTime(timezone=True), nullable=True)  # 结束时间（可选）
    published_at = Column(DateTime(timezone=True), nullable=True)  # 发布时间
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # 关系
    poetry = relationship("Poetry", back_populates="quizzes")
    user = relationship("User", back_populates="quizzes")
    questions = relationship("QuizQuestion", back_populates="quiz", cascade="all, delete-orphan")
    records = relationship("QuizRecord", back_populates="quiz")
    poetries = relationship("Poetry", secondary="quiz_poetry", back_populates="quiz_associations", overlaps="poetry")


class QuizPoetry(Base):
    """测验-诗词关联表（多对多）"""
    __tablename__ = "quiz_poetry"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    quiz_id = Column(UUID(as_uuid=True), ForeignKey("quizzes.id", ondelete="CASCADE"), nullable=False, index=True)
    poetry_id = Column(UUID(as_uuid=True), ForeignKey("poetry.id", ondelete="CASCADE"), nullable=False, index=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class QuizQuestion(Base):
    """测验题目关联表"""
    __tablename__ = "quiz_questions"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    quiz_id = Column(UUID(as_uuid=True), ForeignKey("quizzes.id"), nullable=False, index=True)
    exercise_id = Column(UUID(as_uuid=True), ForeignKey("exercises.id"), nullable=False, index=True)
    poetry_id = Column(UUID(as_uuid=True), ForeignKey("poetry.id"), nullable=True, index=True)  # 关联诗词
    source_exercise_id = Column(UUID(as_uuid=True), ForeignKey("exercises.id"), nullable=True, index=True)  # 来源练习题ID
    order = Column(Integer, nullable=False, default=0)  # 题目顺序
    
    # 关系
    quiz = relationship("Quiz", back_populates="questions")
    exercise = relationship("Exercise", foreign_keys=[exercise_id], back_populates="quiz_questions")
    poetry = relationship("Poetry")
    source_exercise = relationship("Exercise", foreign_keys=[source_exercise_id])


class QuizRecord(Base):
    """测验记录表"""
    __tablename__ = "quiz_records"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    quiz_id = Column(UUID(as_uuid=True), ForeignKey("quizzes.id"), nullable=False, index=True)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    score = Column(Float, nullable=False)
    total_questions = Column(Integer, nullable=False)
    correct_count = Column(Integer, nullable=False)
    started_at = Column(DateTime(timezone=True), server_default=func.now())
    completed_at = Column(DateTime(timezone=True), nullable=False, index=True)
    
    # 关系
    quiz = relationship("Quiz", back_populates="records")
    user = relationship("User", back_populates="quiz_records")
    answers = relationship("QuizAnswer", back_populates="quiz_record", cascade="all, delete-orphan")


class QuizAnswer(Base):
    """测验答案表"""
    __tablename__ = "quiz_answers"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    quiz_record_id = Column(UUID(as_uuid=True), ForeignKey("quiz_records.id"), nullable=False, index=True)
    question_id = Column(UUID(as_uuid=True), ForeignKey("exercises.id"), nullable=False, index=True)
    answer = Column(Text, nullable=False)
    is_correct = Column(Boolean, nullable=False)
    explanation = Column(Text, nullable=True)
    
    # 关系
    quiz_record = relationship("QuizRecord", back_populates="answers")


class WrongQuestion(Base):
    """错题本表"""
    __tablename__ = "wrong_questions"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    question_id = Column(UUID(as_uuid=True), ForeignKey("exercises.id"), nullable=False, index=True)
    wrong_answer = Column(Text, nullable=False)
    ai_explanation = Column(Text, nullable=True)
    wrong_count = Column(Integer, default=1)
    is_mastered = Column(Boolean, default=False, index=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    last_wrong_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # 关系
    user = relationship("User", back_populates="wrong_questions")
    question = relationship("Exercise", back_populates="wrong_questions")


class Achievement(Base):
    """成就定义表"""
    __tablename__ = "achievements"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(100), nullable=False)
    description = Column(Text, nullable=False)
    icon_url = Column(String(255), nullable=True)
    trigger_condition = Column(JSON, nullable=False)  # 触发条件
    points = Column(Integer, default=0)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # 关系
    user_achievements = relationship("UserAchievement", back_populates="achievement")


class UserAchievement(Base):
    """用户成就表"""
    __tablename__ = "user_achievements"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    achievement_id = Column(UUID(as_uuid=True), ForeignKey("achievements.id"), nullable=False, index=True)
    unlocked_at = Column(DateTime(timezone=True), server_default=func.now())
    progress = Column(Integer, default=100)  # 完成进度百分比
    
    # 关系
    user = relationship("User", back_populates="achievements")
    achievement = relationship("Achievement", back_populates="user_achievements")


class AITask(Base):
    """AI任务表"""
    __tablename__ = "ai_tasks"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    task_type = Column(String(50), nullable=False)  # material, exercise, course_design, etc.
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    status = Column(SQLEnum(TaskStatus), default=TaskStatus.PENDING, index=True)
    progress = Column(Integer, default=0)
    input_data = Column(JSON, nullable=False)
    result_data = Column(JSON, nullable=True)
    error_message = Column(Text, nullable=True)
    celery_task_id = Column(String(255), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    started_at = Column(DateTime(timezone=True), nullable=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)


class GradeLevelData(Base):
    """学段基础数据表"""
    __tablename__ = "grade_level_data"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(50), unique=True, nullable=False)
    display_name = Column(String(100), nullable=False)
    order = Column(Integer, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class TextbookVersion(Base):
    """教材版本基础数据表"""
    __tablename__ = "textbook_versions"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(100), unique=True, nullable=False)
    display_name = Column(String(200), nullable=False)
    publisher = Column(String(200), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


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
    generation_type = Column(SQLEnum(ImageGenerationType, values_callable=lambda x: [e.value for e in x]), nullable=False, index=True)
    prompt = Column(Text, nullable=False)  # 完整的图像生成提示词
    user_description = Column(Text, nullable=True)  # 用户提供的描述
    style = Column(SQLEnum(ImageStyle, values_callable=lambda x: [e.value for e in x]), nullable=False)
    size = Column(SQLEnum(ImageSize, values_callable=lambda x: [e.value for e in x]), nullable=False)
    quality = Column(SQLEnum(ImageQuality, values_callable=lambda x: [e.value for e in x]), nullable=False)
    
    # 知识融合信息
    knowledge_points = Column(JSON, nullable=True)  # 融合的知识点
    
    # 服务商信息
    provider = Column(SQLEnum(ServiceProvider, values_callable=lambda x: [e.value for e in x]), nullable=False)
    model_name = Column(String(100), nullable=True)
    
    # 版本管理
    parent_image_id = Column(UUID(as_uuid=True), ForeignKey("poetry_images.id"), nullable=True, index=True)
    version = Column(Integer, default=1)
    adjustment_instruction = Column(Text, nullable=True)  # 调整指令
    
    # 再生成模式
    regeneration_mode = Column(SQLEnum(RegenerationMode, values_callable=lambda x: [e.value for e in x]), nullable=True)
    refinement_type = Column(SQLEnum(RefinementType, values_callable=lambda x: [e.value for e in x]), nullable=True)
    refinement_strength = Column(Float, nullable=True)  # 微调强度 0-1
    
    # 局部重绘信息
    inpaint_mask_path = Column(String(500), nullable=True)  # 遮罩图像路径
    inpaint_coordinates = Column(JSON, nullable=True)  # 重绘区域坐标
    
    # 分享与可见性
    is_shared_to_class = Column(Boolean, default=False, index=True)
    class_id = Column(UUID(as_uuid=True), ForeignKey("classes.id"), nullable=True, index=True)
    is_public = Column(Boolean, default=False, index=True)
    
    # 统计信息
    generation_time = Column(Float, nullable=True)  # 生成耗时（秒）
    view_count = Column(Integer, default=0)
    
    # 审核状态
    is_approved = Column(Boolean, default=True)
    moderation_result = Column(JSON, nullable=True)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now(), index=True)
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # 关系
    poetry = relationship("Poetry", backref="images")
    user = relationship("User", backref="poetry_images")
    parent_image = relationship("PoetryImage", remote_side=[id], backref="versions")
    class_obj = relationship("Class", backref="shared_images")


class ImageGenerationTask(Base):
    """图像生成任务表"""
    __tablename__ = "image_generation_tasks"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    poetry_id = Column(UUID(as_uuid=True), ForeignKey("poetry.id"), nullable=False, index=True)
    
    # 任务信息
    celery_task_id = Column(String(255), unique=True, nullable=True, index=True)
    status = Column(SQLEnum(TaskStatus), default=TaskStatus.PENDING, index=True)
    
    # 生成参数
    generation_type = Column(SQLEnum(ImageGenerationType, values_callable=lambda x: [e.value for e in x]), nullable=False)
    prompt = Column(Text, nullable=False)
    user_description = Column(Text, nullable=True)
    style = Column(SQLEnum(ImageStyle, values_callable=lambda x: [e.value for e in x]), nullable=False)
    size = Column(SQLEnum(ImageSize, values_callable=lambda x: [e.value for e in x]), nullable=False)
    quality = Column(SQLEnum(ImageQuality, values_callable=lambda x: [e.value for e in x]), nullable=False)
    knowledge_points = Column(JSON, nullable=True)
    
    # 服务商信息
    provider = Column(SQLEnum(ServiceProvider, values_callable=lambda x: [e.value for e in x]), nullable=False)
    
    # 结果信息
    result_image_id = Column(UUID(as_uuid=True), ForeignKey("poetry_images.id"), nullable=True, index=True)
    error_message = Column(Text, nullable=True)
    
    # 时间统计
    started_at = Column(DateTime(timezone=True), nullable=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now(), index=True)
    
    # 关系
    user = relationship("User", backref="image_tasks")
    poetry = relationship("Poetry", backref="image_tasks")
    result_image = relationship("PoetryImage", backref="generation_task")
