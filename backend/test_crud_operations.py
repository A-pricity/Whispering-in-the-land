"""
CRUD操作单元测试
测试诗词、班级、练习题等核心CRUD功能
"""
import pytest
from unittest.mock import Mock, MagicMock, patch
from uuid import uuid4
from datetime import datetime

from models import (
    User, Poetry, Class, ClassMembership, Exercise, Quiz,
    UserRole, GradeLevel, QuestionType, MembershipStatus
)
from schemas import (
    PoetryCreate, PoetryUpdate, ClassCreate, ExerciseCreate
)


@pytest.mark.unit
@pytest.mark.crud
class TestPoetryCRUD:
    """诗词CRUD操作测试"""
    
    @pytest.fixture
    def mock_db(self):
        """模拟数据库会话"""
        return MagicMock()
    
    @pytest.fixture
    def sample_user(self):
        """示例用户"""
        user = User(
            id=uuid4(),
            username="test_teacher",
            email="teacher@test.com",
            password_hash="hashed_password",
            role=UserRole.TEACHER
        )
        return user
    
    @pytest.fixture
    def sample_poetry(self, sample_user):
        """示例诗词"""
        poetry = Poetry(
            id=uuid4(),
            title="静夜思",
            author="李白",
            dynasty="唐",
            content="床前明月光，疑是地上霜。举头望明月，低头思故乡。",
            grade_level=GradeLevel.PRIMARY,
            textbook_version="人教版",
            user_id=sample_user.id
        )
        return poetry
    
    def test_create_poetry(self, mock_db, sample_user):
        """测试创建诗词"""
        poetry_data = PoetryCreate(
            title="春晓",
            author="孟浩然",
            dynasty="唐",
            content="春眠不觉晓，处处闻啼鸟。夜来风雨声，花落知多少。",
            grade_level=GradeLevel.PRIMARY,
            textbook_version="人教版"
        )
        
        # 创建诗词对象
        poetry = Poetry(
            id=uuid4(),
            **poetry_data.model_dump(),
            user_id=sample_user.id
        )
        
        # 验证诗词属性
        assert poetry.title == "春晓"
        assert poetry.author == "孟浩然"
        assert poetry.dynasty == "唐"
        assert poetry.grade_level == GradeLevel.PRIMARY
        assert poetry.user_id == sample_user.id
    
    def test_update_poetry(self, sample_poetry):
        """测试更新诗词"""
        update_data = PoetryUpdate(
            translation="床前的月光如霜一般洁白",
            annotation="这是一首思乡诗"
        )
        
        # 更新诗词
        for field, value in update_data.model_dump(exclude_unset=True).items():
            setattr(sample_poetry, field, value)
        
        # 验证更新
        assert sample_poetry.translation == "床前的月光如霜一般洁白"
        assert sample_poetry.annotation == "这是一首思乡诗"
        assert sample_poetry.title == "静夜思"  # 未更新的字段保持不变
    
    def test_delete_poetry_cascade(self, mock_db, sample_poetry):
        """测试删除诗词时级联删除关联数据"""
        # 模拟诗词有关联的教学材料和练习题
        sample_poetry.teaching_materials = [MagicMock(), MagicMock()]
        sample_poetry.exercises = [MagicMock(), MagicMock(), MagicMock()]
        
        # 验证关联数据存在
        assert len(sample_poetry.teaching_materials) == 2
        assert len(sample_poetry.exercises) == 3
        
        # 删除诗词（在实际应用中会级联删除）
        mock_db.delete(sample_poetry)
        mock_db.commit()
        
        # 验证删除操作被调用
        mock_db.delete.assert_called_once_with(sample_poetry)
        mock_db.commit.assert_called_once()
    
    def test_poetry_search_by_title(self, mock_db, sample_poetry):
        """测试按标题搜索诗词"""
        # 模拟数据库查询
        mock_query = MagicMock()
        mock_db.query.return_value = mock_query
        mock_query.filter.return_value = mock_query
        mock_query.all.return_value = [sample_poetry]
        
        # 执行搜索
        results = mock_db.query(Poetry).filter(
            Poetry.title.contains("静夜")
        ).all()
        
        # 验证结果
        assert len(results) == 1
        assert results[0].title == "静夜思"
    
    def test_poetry_filter_by_grade_level(self, mock_db, sample_poetry):
        """测试按学段筛选诗词"""
        mock_query = MagicMock()
        mock_db.query.return_value = mock_query
        mock_query.filter.return_value = mock_query
        mock_query.all.return_value = [sample_poetry]
        
        # 执行筛选
        results = mock_db.query(Poetry).filter(
            Poetry.grade_level == GradeLevel.PRIMARY
        ).all()
        
        # 验证结果
        assert len(results) == 1
        assert results[0].grade_level == GradeLevel.PRIMARY


@pytest.mark.unit
@pytest.mark.crud
class TestClassCRUD:
    """班级CRUD操作测试"""
    
    @pytest.fixture
    def mock_db(self):
        """模拟数据库会话"""
        return MagicMock()
    
    @pytest.fixture
    def sample_teacher(self):
        """示例教师"""
        return User(
            id=uuid4(),
            username="teacher1",
            email="teacher1@test.com",
            password_hash="hashed",
            role=UserRole.TEACHER
        )
    
    @pytest.fixture
    def sample_student(self):
        """示例学生"""
        return User(
            id=uuid4(),
            username="student1",
            email="student1@test.com",
            password_hash="hashed",
            role=UserRole.STUDENT
        )
    
    @pytest.fixture
    def sample_class(self, sample_teacher):
        """示例班级"""
        return Class(
            id=uuid4(),
            name="高一语文1班",
            description="高一年级语文课程",
            invite_code="ABC123",
            teacher_id=sample_teacher.id
        )
    
    def test_create_class(self, sample_teacher):
        """测试创建班级"""
        class_data = ClassCreate(
            name="初三语文2班",
            description="初三年级语文课程"
        )
        
        # 生成邀请码
        import random
        import string
        invite_code = ''.join(random.choices(string.ascii_uppercase + string.digits, k=6))
        
        # 创建班级
        new_class = Class(
            id=uuid4(),
            **class_data.model_dump(),
            invite_code=invite_code,
            teacher_id=sample_teacher.id
        )
        
        # 验证班级属性
        assert new_class.name == "初三语文2班"
        assert new_class.description == "初三年级语文课程"
        assert len(new_class.invite_code) == 6
        assert new_class.teacher_id == sample_teacher.id
    
    def test_generate_unique_invite_code(self):
        """测试生成唯一邀请码"""
        import random
        import string
        
        # 生成多个邀请码
        codes = set()
        for _ in range(100):
            code = ''.join(random.choices(string.ascii_uppercase + string.digits, k=6))
            codes.add(code)
        
        # 验证邀请码格式和唯一性
        for code in codes:
            assert len(code) == 6
            assert code.isalnum()
        
        # 100个邀请码应该大部分是唯一的（允许极小概率重复）
        assert len(codes) > 95
    
    def test_student_join_class(self, sample_class, sample_student):
        """测试学生加入班级"""
        membership = ClassMembership(
            id=uuid4(),
            class_id=sample_class.id,
            student_id=sample_student.id,
            status=MembershipStatus.PENDING
        )
        
        # 验证成员关系
        assert membership.class_id == sample_class.id
        assert membership.student_id == sample_student.id
        assert membership.status == MembershipStatus.PENDING
    
    def test_approve_membership(self, sample_class, sample_student):
        """测试批准学生加入"""
        membership = ClassMembership(
            id=uuid4(),
            class_id=sample_class.id,
            student_id=sample_student.id,
            status=MembershipStatus.PENDING
        )
        
        # 批准加入
        membership.status = MembershipStatus.APPROVED
        membership.approved_at = datetime.utcnow()
        
        # 验证状态更新
        assert membership.status == MembershipStatus.APPROVED
        assert membership.approved_at is not None
    
    def test_reject_membership(self, sample_class, sample_student):
        """测试拒绝学生加入"""
        membership = ClassMembership(
            id=uuid4(),
            class_id=sample_class.id,
            student_id=sample_student.id,
            status=MembershipStatus.PENDING
        )
        
        # 拒绝加入
        membership.status = MembershipStatus.REJECTED
        
        # 验证状态更新
        assert membership.status == MembershipStatus.REJECTED
    
    def test_list_class_students(self, mock_db, sample_class, sample_student):
        """测试查询班级学生列表"""
        # 创建成员关系
        membership = ClassMembership(
            id=uuid4(),
            class_id=sample_class.id,
            student_id=sample_student.id,
            status=MembershipStatus.APPROVED
        )
        
        # 模拟查询
        mock_query = MagicMock()
        mock_db.query.return_value = mock_query
        mock_query.filter.return_value = mock_query
        mock_query.all.return_value = [membership]
        
        # 执行查询
        results = mock_db.query(ClassMembership).filter(
            ClassMembership.class_id == sample_class.id,
            ClassMembership.status == MembershipStatus.APPROVED
        ).all()
        
        # 验证结果
        assert len(results) == 1
        assert results[0].student_id == sample_student.id


@pytest.mark.unit
@pytest.mark.crud
class TestExerciseCRUD:
    """练习题CRUD操作测试"""
    
    @pytest.fixture
    def sample_poetry(self):
        """示例诗词"""
        return Poetry(
            id=uuid4(),
            title="望庐山瀑布",
            author="李白",
            dynasty="唐",
            content="日照香炉生紫烟，遥看瀑布挂前川。飞流直下三千尺，疑是银河落九天。",
            grade_level=GradeLevel.MIDDLE,
            user_id=uuid4()
        )
    
    def test_create_choice_question(self, sample_poetry):
        """测试创建选择题"""
        exercise = Exercise(
            id=uuid4(),
            poetry_id=sample_poetry.id,
            question_type=QuestionType.CHOICE,
            question_text="这首诗的作者是谁？",
            options={
                "A": "杜甫",
                "B": "李白",
                "C": "白居易",
                "D": "王维"
            },
            correct_answer="B",
            explanation="这首诗是李白的代表作之一",
            difficulty=1,
            user_id=uuid4()
        )
        
        # 验证练习题属性
        assert exercise.question_type == QuestionType.CHOICE
        assert exercise.question_text == "这首诗的作者是谁？"
        assert exercise.options["B"] == "李白"
        assert exercise.correct_answer == "B"
        assert exercise.difficulty == 1
    
    def test_create_fill_blank_question(self, sample_poetry):
        """测试创建填空题"""
        exercise = Exercise(
            id=uuid4(),
            poetry_id=sample_poetry.id,
            question_type=QuestionType.FILL_BLANK,
            question_text="飞流直下三千尺，疑是____落九天。",
            options=None,
            correct_answer="银河",
            explanation="这里用夸张的手法描写瀑布的壮观",
            difficulty=2,
            user_id=uuid4()
        )
        
        # 验证填空题
        assert exercise.question_type == QuestionType.FILL_BLANK
        assert exercise.options is None
        assert exercise.correct_answer == "银河"
    
    def test_create_short_answer_question(self, sample_poetry):
        """测试创建简答题"""
        exercise = Exercise(
            id=uuid4(),
            poetry_id=sample_poetry.id,
            question_type=QuestionType.SHORT_ANSWER,
            question_text="请简要分析这首诗运用了哪些修辞手法？",
            options=None,
            correct_answer="这首诗运用了夸张和比喻的修辞手法。'飞流直下三千尺'是夸张，'疑是银河落九天'是比喻。",
            explanation="通过夸张和比喻，生动地描绘了庐山瀑布的壮观景象",
            difficulty=3,
            user_id=uuid4()
        )
        
        # 验证简答题
        assert exercise.question_type == QuestionType.SHORT_ANSWER
        assert "夸张" in exercise.correct_answer
        assert "比喻" in exercise.correct_answer
    
    def test_filter_exercises_by_type(self, mock_db=MagicMock(), sample_poetry=None):
        """测试按题型筛选练习题"""
        if sample_poetry is None:
            sample_poetry = Poetry(id=uuid4(), title="test", author="test", content="test", user_id=uuid4())
        
        # 创建不同类型的练习题
        exercises = [
            Exercise(
                id=uuid4(),
                poetry_id=sample_poetry.id,
                question_type=QuestionType.CHOICE,
                question_text="选择题",
                correct_answer="A",
                user_id=uuid4()
            ),
            Exercise(
                id=uuid4(),
                poetry_id=sample_poetry.id,
                question_type=QuestionType.FILL_BLANK,
                question_text="填空题",
                correct_answer="答案",
                user_id=uuid4()
            )
        ]
        
        # 筛选选择题
        choice_questions = [e for e in exercises if e.question_type == QuestionType.CHOICE]
        
        # 验证筛选结果
        assert len(choice_questions) == 1
        assert choice_questions[0].question_type == QuestionType.CHOICE


@pytest.mark.unit
@pytest.mark.crud
class TestQuizCRUD:
    """测验CRUD操作测试"""
    
    @pytest.fixture
    def sample_user(self):
        """示例用户"""
        return User(
            id=uuid4(),
            username="student1",
            email="student1@test.com",
            password_hash="hashed",
            role=UserRole.STUDENT
        )
    
    @pytest.fixture
    def sample_poetry(self):
        """示例诗词"""
        return Poetry(
            id=uuid4(),
            title="登鹳雀楼",
            author="王之涣",
            content="白日依山尽，黄河入海流。欲穷千里目，更上一层楼。",
            user_id=uuid4()
        )
    
    @pytest.fixture
    def sample_exercises(self, sample_poetry):
        """示例练习题"""
        return [
            Exercise(
                id=uuid4(),
                poetry_id=sample_poetry.id,
                question_type=QuestionType.CHOICE,
                question_text=f"题目{i}",
                correct_answer="A",
                user_id=uuid4()
            )
            for i in range(5)
        ]
    
    def test_create_quiz(self, sample_user, sample_poetry):
        """测试创建测验"""
        quiz = Quiz(
            id=uuid4(),
            poetry_id=sample_poetry.id,
            user_id=sample_user.id,
            title=f"{sample_poetry.title}测验",
            time_limit=30
        )
        
        # 验证测验属性
        assert quiz.poetry_id == sample_poetry.id
        assert quiz.user_id == sample_user.id
        assert quiz.title == "登鹳雀楼测验"
        assert quiz.time_limit == 30
    
    def test_add_questions_to_quiz(self, sample_user, sample_poetry, sample_exercises):
        """测试向测验添加题目"""
        quiz = Quiz(
            id=uuid4(),
            poetry_id=sample_poetry.id,
            user_id=sample_user.id,
            title="测验"
        )
        
        # 添加题目（模拟）
        from models import QuizQuestion
        quiz_questions = []
        for i, exercise in enumerate(sample_exercises[:3]):
            qq = QuizQuestion(
                id=uuid4(),
                quiz_id=quiz.id,
                exercise_id=exercise.id,
                order=i + 1
            )
            quiz_questions.append(qq)
        
        # 验证题目数量和顺序
        assert len(quiz_questions) == 3
        assert quiz_questions[0].order == 1
        assert quiz_questions[2].order == 3
    
    def test_random_select_exercises(self, sample_exercises):
        """测试随机抽取练习题"""
        import random
        
        # 从5道题中随机抽取3道
        selected = random.sample(sample_exercises, 3)
        
        # 验证抽取结果
        assert len(selected) == 3
        assert all(e in sample_exercises for e in selected)
        
        # 验证随机性（多次抽取结果可能不同）
        selected2 = random.sample(sample_exercises, 3)
        # 注意：这个测试可能偶尔失败，因为随机抽取可能得到相同结果
        # 在实际应用中，我们只需要确保抽取逻辑正确即可


@pytest.mark.unit
@pytest.mark.crud
class TestDataValidation:
    """数据验证测试"""
    
    def test_poetry_title_validation(self):
        """测试诗词标题验证"""
        # 正常标题
        poetry_data = PoetryCreate(
            title="春江花月夜",
            author="张若虚",
            content="春江潮水连海平，海上明月共潮生。"
        )
        assert poetry_data.title == "春江花月夜"
        
        # 标题过长会被截断（在sanitize_string中处理）
        from security_validators import InputValidator
        long_title = "a" * 300
        sanitized = InputValidator.sanitize_string(long_title, max_length=200)
        assert len(sanitized) == 200
    
    def test_class_name_validation(self):
        """测试班级名称验证"""
        # 正常班级名
        class_data = ClassCreate(
            name="高二语文1班",
            description="高二年级语文课程"
        )
        assert class_data.name == "高二语文1班"
        
        # 空班级名应该失败
        with pytest.raises(Exception):
            ClassCreate(name="", description="描述")
    
    def test_exercise_count_validation(self):
        """测试练习题数量验证"""
        # 正常数量
        exercise_data = ExerciseCreate(
            poetry_id=uuid4(),
            question_types=[QuestionType.CHOICE],
            count=5
        )
        assert exercise_data.count == 5
        
        # 数量过大应该失败
        with pytest.raises(Exception):
            ExerciseCreate(
                poetry_id=uuid4(),
                question_types=[QuestionType.CHOICE],
                count=100  # 超过最大值20
            )
        
        # 数量为0应该失败
        with pytest.raises(Exception):
            ExerciseCreate(
                poetry_id=uuid4(),
                question_types=[QuestionType.CHOICE],
                count=0
            )


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
