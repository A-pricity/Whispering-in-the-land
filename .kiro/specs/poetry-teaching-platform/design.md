# 设计文档 - 诗词里的山河古诗文AI教辅备课平台

## 概述

本文档描述《诗词里的山河古诗文AI教辅备课平台》的系统架构设计、技术选型和实现方案。平台采用前后端分离的微服务架构，支持教师备课、学生学习、班级管理和AI内容生成等核心功能。

### 设计目标

1. **高性能**：支持高并发的AI任务处理和实时数据推送
2. **可扩展**：支持多AI服务商的灵活集成和功能模块的独立扩展
3. **高可用**：通过容器化部署和服务冗余保证系统稳定性
4. **安全性**：实现完善的认证授权机制和数据隔离
5. **易维护**：清晰的代码结构和完善的文档

### 核心技术栈

- **后端框架**: FastAPI (Python 3.9+)
- **前端框架**: Vue.js 3 + Element Plus
- **数据库**: PostgreSQL 14+
- **缓存/消息队列**: Redis 6+
- **异步任务**: Celery + Redis
- **容器化**: Docker + Docker Compose
- **实时通信**: WebSocket (FastAPI WebSocket)
- **ORM**: SQLAlchemy 2.0
- **认证**: JWT (JSON Web Token)

## 架构设计

### 系统架构图

```
┌─────────────────────────────────────────────────────────────────┐
│                         用户层 (User Layer)                      │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐          │
│  │  教师端Web   │  │  学生端Web   │  │  管理端Web   │          │
│  │   (Vue.js)   │  │   (Vue.js)   │  │   (Vue.js)   │          │
│  └──────────────┘  └──────────────┘  └──────────────┘          │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                      接入层 (Gateway Layer)                      │
│                    ┌──────────────────┐                         │
│                    │  Nginx (反向代理)  │                        │
│                    └──────────────────┘                         │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                     应用层 (Application Layer)                   │
│  ┌────────────────────────────────────────────────────────┐    │
│  │              FastAPI 后端服务                           │    │
│  │  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐ │    │
│  │  │ 用户模块  │ │ 班级模块  │ │ 诗词模块  │ │ AI模块   │ │    │
│  │  └──────────┘ └──────────┘ └──────────┘ └──────────┘ │    │
│  │  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐ │    │
│  │  │ 测验模块  │ │ 成就模块  │ │ 任务模块  │ │WebSocket │ │    │
│  │  └──────────┘ └──────────┘ └──────────┘ └──────────┘ │    │
│  └────────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                     任务层 (Task Layer)                          │
│  ┌────────────────────────────────────────────────────────┐    │
│  │              Celery Worker 集群                         │    │
│  │  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐ │    │
│  │  │ Worker 1  │ │ Worker 2  │ │ Worker 3  │ │ Worker N  │ │    │
│  │  │(AI任务)   │ │(AI任务)   │ │(AI任务)   │ │(AI任务)   │ │    │
│  │  └──────────┘ └──────────┘ └──────────┘ └──────────┘ │    │
│  └────────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                   AI服务层 (AI Service Layer)                    │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐          │
│  │魔搭适配器 │ │智谱适配器 │ │OpenAI适配器│ │其他适配器 │          │
│  └──────────┘ └──────────┘ └──────────┘ └──────────┘          │
│       │             │             │             │               │
│       ▼             ▼             ▼             ▼               │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐          │
│  │魔搭 API   │ │智谱 API   │ │OpenAI API │ │其他 API   │          │
│  └──────────┘ └──────────┘ └──────────┘ └──────────┘          │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                    数据层 (Data Layer)                           │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐         │
│  │  PostgreSQL   │  │    Redis      │  │  文件存储     │         │
│  │  (主数据库)   │  │(缓存/消息队列)│  │  (OSS/本地)   │         │
│  └──────────────┘  └──────────────┘  └──────────────┘         │
└─────────────────────────────────────────────────────────────────┘
```

### 架构说明

1. **用户层**: 提供教师端、学生端和管理端的Web界面，使用Vue.js构建单页应用
2. **接入层**: Nginx作为反向代理，处理静态资源和API请求转发
3. **应用层**: FastAPI提供RESTful API和WebSocket服务，处理业务逻辑
4. **任务层**: Celery Worker集群处理异步AI任务，支持水平扩展
5. **AI服务层**: 适配器模式集成多个AI服务商，实现统一调用接口
6. **数据层**: PostgreSQL存储业务数据，Redis提供缓存和消息队列

## 组件和接口

### 核心模块设计

#### 1. 用户认证模块 (Authentication Module)

**职责**: 处理用户注册、登录、JWT令牌生成和验证

**核心接口**:
```python
# 用户注册
POST /api/v1/auth/register
Request: {
    "username": "string",
    "email": "string",
    "password": "string",
    "role": "teacher|student"
}
Response: {
    "id": "uuid",
    "username": "string",
    "role": "string"
}

# 用户登录
POST /api/v1/auth/login
Request: {
    "username": "string",
    "password": "string"
}
Response: {
    "access_token": "string",
    "token_type": "bearer",
    "user": {
        "id": "uuid",
        "username": "string",
        "role": "string"
    }
}
```

**安全机制**:
- 密码使用bcrypt进行哈希存储
- JWT令牌包含用户ID和角色信息
- 令牌有效期为24小时，支持刷新机制
- 所有受保护的API端点需要验证JWT令牌

#### 2. 班级管理模块 (Class Management Module)

**职责**: 处理班级创建、学生加入、学情监控

**核心接口**:
```python
# 创建班级 (教师)
POST /api/v1/classes
Request: {
    "name": "string",
    "description": "string"
}
Response: {
    "id": "uuid",
    "name": "string",
    "invite_code": "string",
    "teacher_id": "uuid"
}

# 加入班级 (学生)
POST /api/v1/classes/join
Request: {
    "invite_code": "string"
}
Response: {
    "class_id": "uuid",
    "status": "pending|approved"
}

# 查看班级学生列表 (教师)
GET /api/v1/classes/{class_id}/students
Response: {
    "students": [
        {
            "id": "uuid",
            "username": "string",
            "quiz_count": "int",
            "avg_score": "float",
            "wrong_question_count": "int"
        }
    ]
}

# 查看学生详细学情 (教师)
GET /api/v1/classes/{class_id}/students/{student_id}/performance
Response: {
    "student": {
        "id": "uuid",
        "username": "string"
    },
    "quiz_records": [
        {
            "quiz_id": "uuid",
            "poetry_title": "string",
            "score": "float",
            "completed_at": "datetime"
        }
    ],
    "wrong_questions": [
        {
            "question_id": "uuid",
            "question_text": "string",
            "student_answer": "string",
            "correct_answer": "string"
        }
    ]
}
```

**数据模型**:
```python
class Class(Base):
    id: UUID
    name: str
    description: str
    invite_code: str  # 6位随机码
    teacher_id: UUID
    created_at: datetime
    
class ClassMembership(Base):
    id: UUID
    class_id: UUID
    student_id: UUID
    status: str  # pending, approved, rejected
    joined_at: datetime
```

#### 3. API密钥管理模块 (API Key Management Module)

**职责**: 管理多AI服务商的API密钥配置

**核心接口**:
```python
# 添加API密钥
POST /api/v1/api-keys
Request: {
    "provider": "modelscope|zhipu|openai",
    "function_type": "text_generation|image_generation",
    "api_key": "string",
    "name": "string"
}
Response: {
    "id": "uuid",
    "provider": "string",
    "function_type": "string",
    "masked_key": "sk-***abc",
    "is_active": false
}

# 激活密钥
PUT /api/v1/api-keys/{key_id}/activate
Response: {
    "id": "uuid",
    "is_active": true
}

# 查看密钥列表
GET /api/v1/api-keys
Response: {
    "keys": [
        {
            "id": "uuid",
            "provider": "string",
            "function_type": "string",
            "masked_key": "string",
            "is_active": boolean
        }
    ]
}
```

**数据模型**:
```python
class APIKey(Base):
    id: UUID
    user_id: UUID
    provider: str  # modelscope, zhipu, openai
    function_type: str  # text_generation, image_generation
    encrypted_key: str  # AES加密存储
    name: str
    is_active: bool
    created_at: datetime
```

#### 4. AI服务适配器模块 (AI Service Adapter Module)

**职责**: 提供统一的AI服务调用接口，支持多服务商集成

**适配器接口设计**:
```python
from abc import ABC, abstractmethod
from typing import Dict, Any

class AIServiceAdapter(ABC):
    """AI服务适配器基类"""
    
    @abstractmethod
    def generate_text(self, prompt: str, **kwargs) -> str:
        """文本生成"""
        pass
    
    @abstractmethod
    def generate_image(self, prompt: str, **kwargs) -> str:
        """图像生成，返回图片URL"""
        pass
    
    @abstractmethod
    def validate_api_key(self, api_key: str) -> bool:
        """验证API密钥有效性"""
        pass

class ModelScopeAdapter(AIServiceAdapter):
    """魔搭服务适配器"""
    
    def __init__(self, api_key: str):
        self.api_key = api_key
        self.client = ModelScopeClient(api_key)
    
    def generate_text(self, prompt: str, **kwargs) -> str:
        response = self.client.text_generation(
            model="qwen-turbo",
            prompt=prompt,
            **kwargs
        )
        return response.text
    
    def generate_image(self, prompt: str, **kwargs) -> str:
        response = self.client.image_generation(
            model="stable-diffusion",
            prompt=prompt,
            **kwargs
        )
        return response.image_url

class ZhipuAdapter(AIServiceAdapter):
    """智谱服务适配器"""
    
    def __init__(self, api_key: str):
        self.api_key = api_key
        self.client = ZhipuClient(api_key)
    
    def generate_text(self, prompt: str, **kwargs) -> str:
        response = self.client.chat.completions.create(
            model="glm-4",
            messages=[{"role": "user", "content": prompt}],
            **kwargs
        )
        return response.choices[0].message.content
    
    def generate_image(self, prompt: str, **kwargs) -> str:
        response = self.client.images.generations(
            model="cogview-3",
            prompt=prompt,
            **kwargs
        )
        return response.data[0].url

class OpenAIAdapter(AIServiceAdapter):
    """OpenAI服务适配器"""
    
    def __init__(self, api_key: str):
        self.api_key = api_key
        self.client = OpenAI(api_key=api_key)
    
    def generate_text(self, prompt: str, **kwargs) -> str:
        response = self.client.chat.completions.create(
            model="gpt-4",
            messages=[{"role": "user", "content": prompt}],
            **kwargs
        )
        return response.choices[0].message.content
    
    def generate_image(self, prompt: str, **kwargs) -> str:
        response = self.client.images.generate(
            model="dall-e-3",
            prompt=prompt,
            **kwargs
        )
        return response.data[0].url
```

**适配器工厂**:
```python
class AIServiceFactory:
    """AI服务适配器工厂"""
    
    _adapters = {
        "modelscope": ModelScopeAdapter,
        "zhipu": ZhipuAdapter,
        "openai": OpenAIAdapter
    }
    
    @classmethod
    def create_adapter(cls, provider: str, api_key: str) -> AIServiceAdapter:
        """根据服务商创建适配器实例"""
        adapter_class = cls._adapters.get(provider)
        if not adapter_class:
            raise ValueError(f"Unsupported provider: {provider}")
        return adapter_class(api_key)
    
    @classmethod
    def register_adapter(cls, provider: str, adapter_class: type):
        """注册新的适配器"""
        cls._adapters[provider] = adapter_class
```

**AI任务调度器**:
```python
class AITaskScheduler:
    """AI任务智能调度器"""
    
    def __init__(self, db_session):
        self.db = db_session
    
    def get_active_adapter(self, user_id: UUID, function_type: str) -> AIServiceAdapter:
        """获取用户为指定功能配置的激活适配器"""
        # 查询用户激活的API密钥
        api_key_record = self.db.query(APIKey).filter(
            APIKey.user_id == user_id,
            APIKey.function_type == function_type,
            APIKey.is_active == True
        ).first()
        
        if not api_key_record:
            raise ValueError(f"No active API key for {function_type}")
        
        # 解密API密钥
        decrypted_key = decrypt_api_key(api_key_record.encrypted_key)
        
        # 创建适配器
        adapter = AIServiceFactory.create_adapter(
            api_key_record.provider,
            decrypted_key
        )
        
        return adapter
    
    def execute_with_fallback(self, user_id: UUID, function_type: str, 
                             task_func: callable, *args, **kwargs):
        """执行AI任务，支持失败回退"""
        try:
            adapter = self.get_active_adapter(user_id, function_type)
            return task_func(adapter, *args, **kwargs)
        except Exception as e:
            # 记录错误日志
            logger.error(f"AI task failed: {e}")
            # 可以实现自动切换到备用服务商的逻辑
            raise
```

#### 5. 诗词管理模块 (Poetry Management Module)

**职责**: 管理诗词库，支持CRUD操作和检索

**核心接口**:
```python
# 创建诗词
POST /api/v1/poetry
Request: {
    "title": "string",
    "author": "string",
    "dynasty": "string",
    "content": "string",
    "grade_level": "primary|middle|high",
    "textbook_version": "string"
}

# 检索诗词
GET /api/v1/poetry?search=关键词&grade_level=middle&page=1&limit=20
Response: {
    "items": [...],
    "total": "int",
    "page": "int",
    "pages": "int"
}
```

**数据模型**:
```python
class Poetry(Base):
    id: UUID
    title: str
    author: str
    dynasty: str
    content: str
    grade_level: str
    textbook_version: str
    user_id: UUID  # 创建者
    source_syllabus_id: UUID  # 来源大纲
    created_at: datetime
```

#### 6. AI内容生成模块 (AI Content Generation Module)

**职责**: 处理教学材料、练习题、课程设计的AI生成

**Celery任务设计**:
```python
@celery_app.task(bind=True)
def generate_teaching_material(self, user_id: str, poetry_id: str, material_type: str):
    """生成教学材料异步任务"""
    try:
        # 更新任务状态
        self.update_state(state='PROGRESS', meta={'progress': 10})
        
        # 获取诗词信息
        poetry = get_poetry_by_id(poetry_id)
        
        # 获取AI适配器
        scheduler = AITaskScheduler(db_session)
        adapter = scheduler.get_active_adapter(user_id, 'text_generation')
        
        # 构建Prompt
        prompt = build_material_prompt(poetry, material_type)
        
        # 调用AI生成
        self.update_state(state='PROGRESS', meta={'progress': 50})
        content = adapter.generate_text(prompt)
        
        # 保存结果
        material = save_teaching_material(
            poetry_id=poetry_id,
            material_type=material_type,
            content=content,
            user_id=user_id
        )
        
        # 通过WebSocket推送完成通知
        publish_task_update(user_id, {
            'task_id': self.request.id,
            'status': 'completed',
            'result': material.id
        })
        
        return {'material_id': str(material.id)}
        
    except Exception as e:
        logger.error(f"Material generation failed: {e}")
        publish_task_update(user_id, {
            'task_id': self.request.id,
            'status': 'failed',
            'error': str(e)
        })
        raise

@celery_app.task(bind=True)
def generate_exercises(self, user_id: str, poetry_id: str, 
                       question_types: list, count: int):
    """生成练习题异步任务"""
    try:
        self.update_state(state='PROGRESS', meta={'progress': 10})
        
        poetry = get_poetry_by_id(poetry_id)
        scheduler = AITaskScheduler(db_session)
        adapter = scheduler.get_active_adapter(user_id, 'text_generation')
        
        exercises = []
        for q_type in question_types:
            self.update_state(state='PROGRESS', 
                            meta={'progress': 30 + len(exercises) * 10})
            
            prompt = build_exercise_prompt(poetry, q_type, count)
            content = adapter.generate_text(prompt)
            
            # 解析AI返回的题目
            parsed_questions = parse_exercise_response(content, q_type)
            exercises.extend(parsed_questions)
        
        # 批量保存题目
        saved_exercises = save_exercises(poetry_id, exercises, user_id)
        
        publish_task_update(user_id, {
            'task_id': self.request.id,
            'status': 'completed',
            'result': {'count': len(saved_exercises)}
        })
        
        return {'exercise_count': len(saved_exercises)}
        
    except Exception as e:
        logger.error(f"Exercise generation failed: {e}")
        publish_task_update(user_id, {
            'task_id': self.request.id,
            'status': 'failed',
            'error': str(e)
        })
        raise
```

**数据模型**:
```python
class TeachingMaterial(Base):
    id: UUID
    poetry_id: UUID
    material_type: str  # appreciation, imagery_analysis, etc.
    content: str
    user_id: UUID
    created_at: datetime

class Exercise(Base):
    id: UUID
    poetry_id: UUID
    question_type: str  # choice, fill_blank, short_answer
    question_text: str
    options: JSON  # 选择题选项
    correct_answer: str
    explanation: str
    user_id: UUID
    created_at: datetime
```

#### 7. 测验与错题本模块 (Quiz & Wrong Question Module)

**职责**: 处理在线测验、自动批改和错题管理

**核心接口**:
```python
# 创建测验
POST /api/v1/quizzes
Request: {
    "poetry_id": "uuid",
    "question_count": "int"
}
Response: {
    "quiz_id": "uuid",
    "questions": [
        {
            "id": "uuid",
            "question_text": "string",
            "question_type": "string",
            "options": []
        }
    ]
}

# 提交答案
POST /api/v1/quizzes/{quiz_id}/submit
Request: {
    "answers": [
        {
            "question_id": "uuid",
            "answer": "string"
        }
    ]
}
Response: {
    "score": "float",
    "total_questions": "int",
    "correct_count": "int",
    "results": [
        {
            "question_id": "uuid",
            "is_correct": "boolean",
            "explanation": "string"
        }
    ]
}

# 查看错题本
GET /api/v1/wrong-questions?poetry_id=uuid&page=1
Response: {
    "items": [
        {
            "question_id": "uuid",
            "question_text": "string",
            "student_answer": "string",
            "correct_answer": "string",
            "ai_explanation": "string",
            "wrong_count": "int"
        }
    ]
}
```

**批改逻辑**:
```python
class QuizGrader:
    """测验批改器"""
    
    def __init__(self, ai_scheduler: AITaskScheduler):
        self.ai_scheduler = ai_scheduler
    
    def grade_quiz(self, quiz_id: UUID, answers: list, user_id: UUID) -> dict:
        """批改测验"""
        results = []
        correct_count = 0
        
        for answer in answers:
            question = get_question_by_id(answer['question_id'])
            
            if question.question_type in ['choice', 'fill_blank']:
                # 客观题直接比对
                is_correct = self._grade_objective(question, answer['answer'])
            else:
                # 主观题调用AI批改
                is_correct = self._grade_subjective(
                    question, answer['answer'], user_id
                )
            
            if is_correct:
                correct_count += 1
            else:
                # 错题自动加入错题本
                self._add_to_wrong_book(user_id, question, answer['answer'])
                # 生成AI解析
                explanation = self._generate_explanation(
                    question, answer['answer'], user_id
                )
            
            results.append({
                'question_id': question.id,
                'is_correct': is_correct,
                'explanation': explanation if not is_correct else None
            })
        
        score = (correct_count / len(answers)) * 100
        
        # 保存测验记录
        save_quiz_record(quiz_id, user_id, score, results)
        
        return {
            'score': score,
            'correct_count': correct_count,
            'total_questions': len(answers),
            'results': results
        }
    
    def _grade_objective(self, question, answer: str) -> bool:
        """批改客观题"""
        return answer.strip().lower() == question.correct_answer.strip().lower()
    
    def _grade_subjective(self, question, answer: str, user_id: UUID) -> bool:
        """AI批改主观题"""
        adapter = self.ai_scheduler.get_active_adapter(user_id, 'text_generation')
        
        prompt = f"""
        请判断以下答案是否正确：
        
        题目：{question.question_text}
        标准答案：{question.correct_answer}
        学生答案：{answer}
        
        请只回答"正确"或"错误"。
        """
        
        result = adapter.generate_text(prompt)
        return "正确" in result
    
    def _generate_explanation(self, question, wrong_answer: str, 
                             user_id: UUID) -> str:
        """生成错题解析"""
        adapter = self.ai_scheduler.get_active_adapter(user_id, 'text_generation')
        
        prompt = f"""
        请为以下错题生成详细解析：
        
        题目：{question.question_text}
        正确答案：{question.correct_answer}
        学生答案：{wrong_answer}
        
        请分析学生为什么会答错，并给出正确的解题思路。
        """
        
        return adapter.generate_text(prompt)
```

**数据模型**:
```python
class Quiz(Base):
    id: UUID
    poetry_id: UUID
    user_id: UUID
    created_at: datetime

class QuizQuestion(Base):
    id: UUID
    quiz_id: UUID
    exercise_id: UUID

class QuizRecord(Base):
    id: UUID
    quiz_id: UUID
    user_id: UUID
    score: float
    completed_at: datetime

class QuizAnswer(Base):
    id: UUID
    quiz_record_id: UUID
    question_id: UUID
    answer: str
    is_correct: bool
    explanation: str

class WrongQuestion(Base):
    id: UUID
    user_id: UUID
    question_id: UUID
    wrong_answer: str
    ai_explanation: str
    wrong_count: int  # 错误次数
    is_mastered: bool  # 是否已掌握
    created_at: datetime
```

#### 8. WebSocket实时通信模块

**职责**: 实现服务器到客户端的实时消息推送

**WebSocket连接管理**:
```python
from fastapi import WebSocket
from typing import Dict, Set

class ConnectionManager:
    """WebSocket连接管理器"""
    
    def __init__(self):
        # 用户ID -> WebSocket连接集合
        self.active_connections: Dict[str, Set[WebSocket]] = {}
    
    async def connect(self, websocket: WebSocket, user_id: str):
        """建立连接"""
        await websocket.accept()
        if user_id not in self.active_connections:
            self.active_connections[user_id] = set()
        self.active_connections[user_id].add(websocket)
    
    def disconnect(self, websocket: WebSocket, user_id: str):
        """断开连接"""
        if user_id in self.active_connections:
            self.active_connections[user_id].discard(websocket)
            if not self.active_connections[user_id]:
                del self.active_connections[user_id]
    
    async def send_personal_message(self, message: dict, user_id: str):
        """发送个人消息"""
        if user_id in self.active_connections:
            for connection in self.active_connections[user_id]:
                try:
                    await connection.send_json(message)
                except Exception as e:
                    logger.error(f"Failed to send message: {e}")

manager = ConnectionManager()

@app.websocket("/ws/{user_id}")
async def websocket_endpoint(websocket: WebSocket, user_id: str):
    """WebSocket端点"""
    await manager.connect(websocket, user_id)
    try:
        while True:
            # 保持连接，接收心跳
            data = await websocket.receive_text()
            if data == "ping":
                await websocket.send_text("pong")
    except WebSocketDisconnect:
        manager.disconnect(websocket, user_id)
```

**任务状态推送**:
```python
def publish_task_update_sync(user_id: str, message: dict):
    """同步发布任务更新（在Celery Worker中调用）"""
    # 将消息发布到Redis
    redis_client.publish(
        f"task_updates:{user_id}",
        json.dumps(message)
    )

# FastAPI应用中订阅Redis消息
async def redis_subscriber():
    """Redis消息订阅器"""
    pubsub = redis_client.pubsub()
    pubsub.psubscribe("task_updates:*")
    
    for message in pubsub.listen():
        if message['type'] == 'pmessage':
            channel = message['channel'].decode()
            user_id = channel.split(':')[1]
            data = json.loads(message['data'])
            
            # 通过WebSocket推送给用户
            await manager.send_personal_message(data, user_id)
```

## 数据模型

### 核心实体关系图 (ERD)

```
┌─────────────┐         ┌─────────────┐         ┌─────────────┐
│    User     │         │    Class    │         │   Poetry    │
├─────────────┤         ├─────────────┤         ├─────────────┤
│ id (PK)     │────┐    │ id (PK)     │    ┌────│ id (PK)     │
│ username    │    │    │ name        │    │    │ title       │
│ email       │    │    │ invite_code │    │    │ author      │
│ password    │    │    │ teacher_id  │────┘    │ content     │
│ role        │    │    │ created_at  │         │ grade_level │
│ created_at  │    │    └─────────────┘         │ user_id     │
└─────────────┘    │                            └─────────────┘
       │           │                                    │
       │           │    ┌─────────────────┐            │
       │           └────│ClassMembership  │            │
       │                ├─────────────────┤            │
       │                │ id (PK)         │            │
       │                │ class_id (FK)   │            │
       │                │ student_id (FK) │            │
       │                │ status          │            │
       │                └─────────────────┘            │
       │                                               │
       │           ┌─────────────┐                     │
       └───────────│   APIKey    │                     │
                   ├─────────────┤                     │
                   │ id (PK)     │                     │
                   │ user_id(FK) │                     │
                   │ provider    │                     │
                   │ func_type   │                     │
                   │ encrypted   │                     │
                   │ is_active   │                     │
                   └─────────────┘                     │
                                                       │
       ┌───────────────────────────────────────────────┤
       │                                               │
┌─────────────┐         ┌─────────────┐         ┌─────────────┐
│  Exercise   │         │    Quiz     │         │ Teaching    │
├─────────────┤         ├─────────────┤         │ Material    │
│ id (PK)     │    ┌────│ id (PK)     │         ├─────────────┤
│ poetry_id   │────┘    │ poetry_id   │────┐    │ id (PK)     │
│ q_type      │         │ user_id     │    │    │ poetry_id   │
│ q_text      │         │ created_at  │    │    │ type        │
│ answer      │         └─────────────┘    │    │ content     │
│ explanation │                │           │    │ user_id     │
└─────────────┘                │           │    └─────────────┘
       │                       │           │
       │                ┌──────────────┐   │
       │                │ QuizRecord   │   │
       │                ├──────────────┤   │
       │                │ id (PK)      │   │
       │                │ quiz_id (FK) │───┘
       │                │ user_id (FK) │
       │                │ score        │
       │                │ completed_at │
       │                └──────────────┘
       │                       │
       │                ┌──────────────┐
       │                │ QuizAnswer   │
       │                ├──────────────┤
       │                │ id (PK)      │
       │                │ record_id    │
       │                │ question_id  │───┐
       │                │ answer       │   │
       │                │ is_correct   │   │
       │                └──────────────┘   │
       │                                   │
       │                ┌──────────────┐   │
       └────────────────│WrongQuestion │───┘
                        ├──────────────┤
                        │ id (PK)      │
                        │ user_id (FK) │
                        │ question_id  │
                        │ wrong_answer │
                        │ explanation  │
                        │ wrong_count  │
                        │ is_mastered  │
                        └──────────────┘
```

### 数据库索引策略

为提高查询性能，需要创建以下索引：

```sql
-- 用户表
CREATE INDEX idx_user_username ON users(username);
CREATE INDEX idx_user_email ON users(email);
CREATE INDEX idx_user_role ON users(role);

-- 班级表
CREATE INDEX idx_class_teacher ON classes(teacher_id);
CREATE INDEX idx_class_invite_code ON classes(invite_code);

-- 班级成员表
CREATE INDEX idx_membership_class ON class_memberships(class_id);
CREATE INDEX idx_membership_student ON class_memberships(student_id);
CREATE INDEX idx_membership_status ON class_memberships(status);

-- 诗词表
CREATE INDEX idx_poetry_user ON poetry(user_id);
CREATE INDEX idx_poetry_grade ON poetry(grade_level);
CREATE INDEX idx_poetry_title ON poetry(title);
CREATE FULLTEXT INDEX idx_poetry_content ON poetry(content);

-- API密钥表
CREATE INDEX idx_apikey_user ON api_keys(user_id);
CREATE INDEX idx_apikey_provider ON api_keys(provider);
CREATE INDEX idx_apikey_function ON api_keys(function_type);
CREATE INDEX idx_apikey_active ON api_keys(is_active);

-- 练习题表
CREATE INDEX idx_exercise_poetry ON exercises(poetry_id);
CREATE INDEX idx_exercise_type ON exercises(question_type);

-- 测验表
CREATE INDEX idx_quiz_user ON quizzes(user_id);
CREATE INDEX idx_quiz_poetry ON quizzes(poetry_id);

-- 测验记录表
CREATE INDEX idx_quiz_record_user ON quiz_records(user_id);
CREATE INDEX idx_quiz_record_quiz ON quiz_records(quiz_id);
CREATE INDEX idx_quiz_record_completed ON quiz_records(completed_at);

-- 错题表
CREATE INDEX idx_wrong_question_user ON wrong_questions(user_id);
CREATE INDEX idx_wrong_question_question ON wrong_questions(question_id);
CREATE INDEX idx_wrong_question_mastered ON wrong_questions(is_mastered);
```

## 错误处理

### 错误码设计

采用统一的错误响应格式：

```json
{
    "error": {
        "code": "ERROR_CODE",
        "message": "用户友好的错误消息",
        "details": {
            "field": "具体字段",
            "reason": "详细原因"
        }
    },
    "request_id": "uuid"
}
```

**错误码分类**:

```python
class ErrorCode:
    # 认证错误 (1xxx)
    UNAUTHORIZED = "1001"
    INVALID_TOKEN = "1002"
    TOKEN_EXPIRED = "1003"
    INSUFFICIENT_PERMISSION = "1004"
    
    # 验证错误 (2xxx)
    VALIDATION_ERROR = "2001"
    INVALID_INPUT = "2002"
    DUPLICATE_ENTRY = "2003"
    
    # 资源错误 (3xxx)
    RESOURCE_NOT_FOUND = "3001"
    RESOURCE_ALREADY_EXISTS = "3002"
    RESOURCE_CONFLICT = "3003"
    
    # AI服务错误 (4xxx)
    AI_SERVICE_ERROR = "4001"
    API_KEY_INVALID = "4002"
    API_KEY_NOT_CONFIGURED = "4003"
    AI_QUOTA_EXCEEDED = "4004"
    
    # 业务逻辑错误 (5xxx)
    CLASS_FULL = "5001"
    ALREADY_IN_CLASS = "5002"
    QUIZ_ALREADY_SUBMITTED = "5003"
    
    # 系统错误 (9xxx)
    INTERNAL_ERROR = "9001"
    DATABASE_ERROR = "9002"
    TASK_QUEUE_ERROR = "9003"
```

### 异常处理中间件

```python
from fastapi import Request, status
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """处理请求验证错误"""
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "error": {
                "code": ErrorCode.VALIDATION_ERROR,
                "message": "请求参数验证失败",
                "details": exc.errors()
            },
            "request_id": request.state.request_id
        }
    )

@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    """处理通用异常"""
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "error": {
                "code": ErrorCode.INTERNAL_ERROR,
                "message": "服务器内部错误",
                "details": str(exc) if settings.DEBUG else None
            },
            "request_id": request.state.request_id
        }
    )

class AIServiceException(Exception):
    """AI服务异常"""
    def __init__(self, message: str, provider: str, error_code: str = None):
        self.message = message
        self.provider = provider
        self.error_code = error_code or ErrorCode.AI_SERVICE_ERROR
        super().__init__(self.message)

@app.exception_handler(AIServiceException)
async def ai_service_exception_handler(request: Request, exc: AIServiceException):
    """处理AI服务异常"""
    return JSONResponse(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        content={
            "error": {
                "code": exc.error_code,
                "message": f"AI服务调用失败: {exc.message}",
                "details": {
                    "provider": exc.provider
                }
            },
            "request_id": request.state.request_id
        }
    )
```

### 重试机制

对于AI服务调用，实施指数退避重试策略：

```python
from tenacity import retry, stop_after_attempt, wait_exponential

@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=2, max=10),
    reraise=True
)
def call_ai_service_with_retry(adapter: AIServiceAdapter, prompt: str):
    """带重试的AI服务调用"""
    try:
        return adapter.generate_text(prompt)
    except Exception as e:
        logger.warning(f"AI service call failed, retrying: {e}")
        raise
```

## 测试策略

### 单元测试

**测试覆盖目标**: 80%以上代码覆盖率

**关键测试模块**:

1. **AI适配器测试**:
```python
import pytest
from unittest.mock import Mock, patch

class TestModelScopeAdapter:
    """魔搭适配器单元测试"""
    
    def test_generate_text_success(self):
        """测试文本生成成功场景"""
        adapter = ModelScopeAdapter(api_key="test_key")
        
        with patch.object(adapter.client, 'text_generation') as mock_gen:
            mock_gen.return_value = Mock(text="生成的文本")
            
            result = adapter.generate_text("测试提示词")
            
            assert result == "生成的文本"
            mock_gen.assert_called_once()
    
    def test_generate_text_api_error(self):
        """测试API调用失败场景"""
        adapter = ModelScopeAdapter(api_key="invalid_key")
        
        with patch.object(adapter.client, 'text_generation') as mock_gen:
            mock_gen.side_effect = Exception("API Error")
            
            with pytest.raises(Exception):
                adapter.generate_text("测试提示词")

class TestAIServiceFactory:
    """AI服务工厂测试"""
    
    def test_create_adapter_success(self):
        """测试创建适配器成功"""
        adapter = AIServiceFactory.create_adapter("modelscope", "test_key")
        assert isinstance(adapter, ModelScopeAdapter)
    
    def test_create_adapter_unsupported_provider(self):
        """测试不支持的服务商"""
        with pytest.raises(ValueError):
            AIServiceFactory.create_adapter("unknown", "test_key")
    
    def test_register_new_adapter(self):
        """测试注册新适配器"""
        class CustomAdapter(AIServiceAdapter):
            pass
        
        AIServiceFactory.register_adapter("custom", CustomAdapter)
        adapter = AIServiceFactory.create_adapter("custom", "test_key")
        assert isinstance(adapter, CustomAdapter)
```

2. **CRUD操作测试**:
```python
class TestPoetryCRUD:
    """诗词CRUD测试"""
    
    @pytest.fixture
    def db_session(self):
        """测试数据库会话"""
        engine = create_engine("sqlite:///:memory:")
        Base.metadata.create_all(engine)
        Session = sessionmaker(bind=engine)
        session = Session()
        yield session
        session.close()
    
    def test_create_poetry(self, db_session):
        """测试创建诗词"""
        poetry_data = {
            "title": "静夜思",
            "author": "李白",
            "dynasty": "唐",
            "content": "床前明月光...",
            "grade_level": "primary",
            "user_id": uuid4()
        }
        
        poetry = create_poetry(db_session, poetry_data)
        
        assert poetry.id is not None
        assert poetry.title == "静夜思"
    
    def test_search_poetry(self, db_session):
        """测试诗词检索"""
        # 创建测试数据
        create_poetry(db_session, {...})
        
        results = search_poetry(db_session, search="李白", grade_level="primary")
        
        assert len(results) > 0
        assert all(p.author == "李白" for p in results)
```

3. **认证授权测试**:
```python
class TestAuthentication:
    """认证测试"""
    
    def test_create_access_token(self):
        """测试JWT令牌生成"""
        user_data = {"sub": str(uuid4()), "role": "teacher"}
        token = create_access_token(user_data)
        
        assert token is not None
        assert isinstance(token, str)
    
    def test_verify_token_valid(self):
        """测试验证有效令牌"""
        user_data = {"sub": str(uuid4()), "role": "teacher"}
        token = create_access_token(user_data)
        
        decoded = verify_token(token)
        
        assert decoded["sub"] == user_data["sub"]
        assert decoded["role"] == user_data["role"]
    
    def test_verify_token_expired(self):
        """测试过期令牌"""
        # 创建已过期的令牌
        token = create_access_token({"sub": "test"}, expires_delta=-1)
        
        with pytest.raises(JWTError):
            verify_token(token)
```

### 集成测试

使用TestClient测试完整的API调用链路：

```python
from fastapi.testclient import TestClient

class TestClassManagementAPI:
    """班级管理API集成测试"""
    
    @pytest.fixture
    def client(self):
        """测试客户端"""
        return TestClient(app)
    
    @pytest.fixture
    def teacher_token(self, client):
        """教师令牌"""
        response = client.post("/api/v1/auth/register", json={
            "username": "teacher1",
            "email": "teacher@test.com",
            "password": "password123",
            "role": "teacher"
        })
        login_response = client.post("/api/v1/auth/login", json={
            "username": "teacher1",
            "password": "password123"
        })
        return login_response.json()["access_token"]
    
    def test_create_class_flow(self, client, teacher_token):
        """测试创建班级完整流程"""
        headers = {"Authorization": f"Bearer {teacher_token}"}
        
        # 创建班级
        response = client.post(
            "/api/v1/classes",
            json={"name": "高一1班", "description": "测试班级"},
            headers=headers
        )
        
        assert response.status_code == 201
        data = response.json()
        assert "invite_code" in data
        
        class_id = data["id"]
        invite_code = data["invite_code"]
        
        # 学生加入班级
        student_response = client.post("/api/v1/auth/register", json={
            "username": "student1",
            "email": "student@test.com",
            "password": "password123",
            "role": "student"
        })
        
        student_login = client.post("/api/v1/auth/login", json={
            "username": "student1",
            "password": "password123"
        })
        student_token = student_login.json()["access_token"]
        
        join_response = client.post(
            "/api/v1/classes/join",
            json={"invite_code": invite_code},
            headers={"Authorization": f"Bearer {student_token}"}
        )
        
        assert join_response.status_code == 200
        
        # 教师查看班级学生
        students_response = client.get(
            f"/api/v1/classes/{class_id}/students",
            headers=headers
        )
        
        assert students_response.status_code == 200
        students = students_response.json()["students"]
        assert len(students) > 0
```

### 端到端测试

使用Playwright进行前端E2E测试：

```python
from playwright.sync_api import Page, expect

def test_teacher_workflow(page: Page):
    """教师完整工作流测试"""
    
    # 1. 登录
    page.goto("http://localhost:8080/login")
    page.fill('input[name="username"]', "teacher1")
    page.fill('input[name="password"]', "password123")
    page.click('button[type="submit"]')
    
    # 2. 创建班级
    page.click('text=班级管理')
    page.click('text=创建班级')
    page.fill('input[name="className"]', "高一1班")
    page.fill('textarea[name="description"]', "测试班级")
    page.click('button:has-text("确定")')
    
    # 3. 验证班级创建成功
    expect(page.locator('text=高一1班')).to_be_visible()
    
    # 4. 上传教学大纲
    page.click('text=教学大纲')
    page.click('text=上传大纲')
    page.set_input_files('input[type="file"]', "test_syllabus.docx")
    page.click('button:has-text("上传")')
    
    # 5. 等待AI处理完成
    expect(page.locator('text=处理完成')).to_be_visible(timeout=60000)
    
    # 6. 查看提取的诗词
    page.click('text=诗词库')
    expect(page.locator('.poetry-item')).to_have_count_greater_than(0)
    
    # 7. 生成教学材料
    page.click('.poetry-item').first
    page.click('text=生成材料')
    page.click('text=诗歌鉴赏')
    
    # 8. 验证材料生成
    expect(page.locator('text=生成成功')).to_be_visible(timeout=30000)
```

### 性能测试

使用Locust进行负载测试：

```python
from locust import HttpUser, task, between

class TeacherUser(HttpUser):
    """教师用户负载测试"""
    wait_time = between(1, 3)
    
    def on_start(self):
        """登录获取令牌"""
        response = self.client.post("/api/v1/auth/login", json={
            "username": "teacher1",
            "password": "password123"
        })
        self.token = response.json()["access_token"]
        self.headers = {"Authorization": f"Bearer {self.token}"}
    
    @task(3)
    def view_poetry_list(self):
        """查看诗词列表"""
        self.client.get("/api/v1/poetry", headers=self.headers)
    
    @task(2)
    def search_poetry(self):
        """搜索诗词"""
        self.client.get(
            "/api/v1/poetry?search=李白",
            headers=self.headers
        )
    
    @task(1)
    def generate_material(self):
        """生成教学材料"""
        self.client.post(
            "/api/v1/teaching-materials",
            json={
                "poetry_id": "test-uuid",
                "material_type": "appreciation"
            },
            headers=self.headers
        )

# 运行: locust -f load_test.py --host=http://localhost:8000
```

**性能指标目标**:
- API响应时间: P95 < 200ms
- AI任务处理时间: P95 < 30s
- 并发用户数: 支持1000+
- 数据库查询: P95 < 50ms

## 部署架构

### Docker Compose配置

```yaml
version: '3.8'

services:
  # PostgreSQL数据库
  postgres:
    image: postgres:14-alpine
    environment:
      POSTGRES_DB: poetry_platform
      POSTGRES_USER: postgres
      POSTGRES_PASSWORD: ${DB_PASSWORD}
    volumes:
      - postgres_data:/var/lib/postgresql/data
    ports:
      - "5432:5432"
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U postgres"]
      interval: 10s
      timeout: 5s
      retries: 5

  # Redis缓存和消息队列
  redis:
    image: redis:6-alpine
    command: redis-server --appendonly yes
    volumes:
      - redis_data:/data
    ports:
      - "6379:6379"
    healthcheck:
      test: ["CMD", "redis-cli", "ping"]
      interval: 10s
      timeout: 3s
      retries: 5

  # FastAPI后端服务
  backend:
    build:
      context: ./backend
      dockerfile: Dockerfile
    environment:
      DATABASE_URL: postgresql://postgres:${DB_PASSWORD}@postgres:5432/poetry_platform
      REDIS_URL: redis://redis:6379/0
      JWT_SECRET: ${JWT_SECRET}
      CORS_ORIGINS: ${CORS_ORIGINS}
    depends_on:
      postgres:
        condition: service_healthy
      redis:
        condition: service_healthy
    ports:
      - "8000:8000"
    volumes:
      - ./backend:/app
      - upload_files:/app/uploads
    command: uvicorn main:app --host 0.0.0.0 --port 8000 --reload

  # Celery Worker (AI任务处理)
  celery_worker:
    build:
      context: ./backend
      dockerfile: Dockerfile
    environment:
      DATABASE_URL: postgresql://postgres:${DB_PASSWORD}@postgres:5432/poetry_platform
      REDIS_URL: redis://redis:6379/0
    depends_on:
      - postgres
      - redis
    volumes:
      - ./backend:/app
      - upload_files:/app/uploads
    command: celery -A tasks.celery_app worker --loglevel=info --concurrency=4

  # Celery Beat (定时任务调度)
  celery_beat:
    build:
      context: ./backend
      dockerfile: Dockerfile
    environment:
      DATABASE_URL: postgresql://postgres:${DB_PASSWORD}@postgres:5432/poetry_platform
      REDIS_URL: redis://redis:6379/0
    depends_on:
      - postgres
      - redis
    volumes:
      - ./backend:/app
    command: celery -A tasks.celery_app beat --loglevel=info

  # Vue.js前端
  frontend:
    build:
      context: ./frontend
      dockerfile: Dockerfile
    ports:
      - "8080:80"
    depends_on:
      - backend
    volumes:
      - ./frontend/nginx.conf:/etc/nginx/nginx.conf:ro

  # Nginx反向代理
  nginx:
    image: nginx:alpine
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./nginx/nginx.conf:/etc/nginx/nginx.conf:ro
      - ./nginx/ssl:/etc/nginx/ssl:ro
    depends_on:
      - backend
      - frontend

volumes:
  postgres_data:
  redis_data:
  upload_files:
```

### 环境变量配置

```bash
# .env文件
DB_PASSWORD=your_secure_password
JWT_SECRET=your_jwt_secret_key
CORS_ORIGINS=http://localhost:8080,https://yourdomain.com

# AI服务配置（可选，用户自行配置）
# MODELSCOPE_API_KEY=your_modelscope_key
# ZHIPU_API_KEY=your_zhipu_key
# OPENAI_API_KEY=your_openai_key
```

### 生产环境优化

1. **数据库连接池**:
```python
from sqlalchemy import create_engine
from sqlalchemy.pool import QueuePool

engine = create_engine(
    DATABASE_URL,
    poolclass=QueuePool,
    pool_size=20,
    max_overflow=40,
    pool_pre_ping=True,
    pool_recycle=3600
)
```

2. **Redis连接池**:
```python
import redis
from redis.connection import ConnectionPool

redis_pool = ConnectionPool.from_url(
    REDIS_URL,
    max_connections=50,
    decode_responses=True
)
redis_client = redis.Redis(connection_pool=redis_pool)
```

3. **Celery配置优化**:
```python
celery_app.conf.update(
    task_serializer='json',
    accept_content=['json'],
    result_serializer='json',
    timezone='Asia/Shanghai',
    enable_utc=True,
    task_track_started=True,
    task_time_limit=300,  # 5分钟超时
    task_soft_time_limit=240,  # 4分钟软超时
    worker_prefetch_multiplier=4,
    worker_max_tasks_per_child=1000,
    broker_connection_retry_on_startup=True
)
```

4. **Nginx配置**:
```nginx
upstream backend_api {
    least_conn;
    server backend:8000 max_fails=3 fail_timeout=30s;
}

server {
    listen 80;
    server_name yourdomain.com;
    
    # 重定向到HTTPS
    return 301 https://$server_name$request_uri;
}

server {
    listen 443 ssl http2;
    server_name yourdomain.com;
    
    ssl_certificate /etc/nginx/ssl/cert.pem;
    ssl_certificate_key /etc/nginx/ssl/key.pem;
    
    # 前端静态资源
    location / {
        proxy_pass http://frontend;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
    
    # API请求
    location /api/ {
        proxy_pass http://backend_api;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        
        # 超时设置
        proxy_connect_timeout 60s;
        proxy_send_timeout 60s;
        proxy_read_timeout 60s;
    }
    
    # WebSocket
    location /ws/ {
        proxy_pass http://backend_api;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        
        # WebSocket超时
        proxy_read_timeout 3600s;
        proxy_send_timeout 3600s;
    }
    
    # 文件上传大小限制
    client_max_body_size 50M;
    
    # Gzip压缩
    gzip on;
    gzip_vary on;
    gzip_min_length 1024;
    gzip_types text/plain text/css text/xml text/javascript 
               application/json application/javascript application/xml+rss;
}
```

### 监控和日志

1. **日志配置**:
```python
import logging
from logging.handlers import RotatingFileHandler

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        RotatingFileHandler(
            'logs/app.log',
            maxBytes=10485760,  # 10MB
            backupCount=10
        ),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)
```

2. **性能监控**:
```python
from prometheus_client import Counter, Histogram, generate_latest
from fastapi import Request
import time

# 定义指标
request_count = Counter(
    'http_requests_total',
    'Total HTTP requests',
    ['method', 'endpoint', 'status']
)

request_duration = Histogram(
    'http_request_duration_seconds',
    'HTTP request duration',
    ['method', 'endpoint']
)

@app.middleware("http")
async def monitor_requests(request: Request, call_next):
    """请求监控中间件"""
    start_time = time.time()
    
    response = await call_next(request)
    
    duration = time.time() - start_time
    
    request_count.labels(
        method=request.method,
        endpoint=request.url.path,
        status=response.status_code
    ).inc()
    
    request_duration.labels(
        method=request.method,
        endpoint=request.url.path
    ).observe(duration)
    
    return response

@app.get("/metrics")
async def metrics():
    """Prometheus指标端点"""
    return Response(generate_latest(), media_type="text/plain")
```

### 备份策略

1. **数据库备份**:
```bash
#!/bin/bash
# backup_db.sh

BACKUP_DIR="/backups/postgres"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
BACKUP_FILE="$BACKUP_DIR/poetry_platform_$TIMESTAMP.sql"

# 创建备份
docker exec postgres pg_dump -U postgres poetry_platform > $BACKUP_FILE

# 压缩备份
gzip $BACKUP_FILE

# 删除7天前的备份
find $BACKUP_DIR -name "*.sql.gz" -mtime +7 -delete

echo "Backup completed: $BACKUP_FILE.gz"
```

2. **文件备份**:
```bash
#!/bin/bash
# backup_files.sh

BACKUP_DIR="/backups/files"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
SOURCE_DIR="/app/uploads"

# 使用rsync增量备份
rsync -av --delete $SOURCE_DIR $BACKUP_DIR/latest/

# 创建快照
cp -al $BACKUP_DIR/latest $BACKUP_DIR/snapshot_$TIMESTAMP

echo "File backup completed"
```

## 安全考虑

### 数据加密

1. **API密钥加密存储**:
```python
from cryptography.fernet import Fernet
import base64
import os

class EncryptionService:
    """加密服务"""
    
    def __init__(self):
        # 从环境变量获取加密密钥
        key = os.getenv('ENCRYPTION_KEY')
        if not key:
            raise ValueError("ENCRYPTION_KEY not set")
        self.cipher = Fernet(key.encode())
    
    def encrypt(self, plaintext: str) -> str:
        """加密"""
        encrypted = self.cipher.encrypt(plaintext.encode())
        return base64.b64encode(encrypted).decode()
    
    def decrypt(self, ciphertext: str) -> str:
        """解密"""
        encrypted = base64.b64decode(ciphertext.encode())
        decrypted = self.cipher.decrypt(encrypted)
        return decrypted.decode()

# 使用示例
encryption_service = EncryptionService()

def save_api_key(user_id: UUID, provider: str, api_key: str):
    """保存加密的API密钥"""
    encrypted_key = encryption_service.encrypt(api_key)
    
    db_key = APIKey(
        user_id=user_id,
        provider=provider,
        encrypted_key=encrypted_key
    )
    db.add(db_key)
    db.commit()
```

2. **敏感数据脱敏**:
```python
def mask_api_key(api_key: str) -> str:
    """API密钥脱敏显示"""
    if len(api_key) <= 8:
        return "***"
    return f"{api_key[:4]}***{api_key[-4:]}"

def mask_email(email: str) -> str:
    """邮箱脱敏"""
    local, domain = email.split('@')
    if len(local) <= 3:
        masked_local = local[0] + '***'
    else:
        masked_local = local[:2] + '***' + local[-1]
    return f"{masked_local}@{domain}"
```

### 访问控制

1. **基于角色的访问控制(RBAC)**:
```python
from functools import wraps
from fastapi import HTTPException, status

def require_role(*allowed_roles):
    """角色权限装饰器"""
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, current_user: User = Depends(get_current_user), **kwargs):
            if current_user.role not in allowed_roles:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Insufficient permissions"
                )
            return await func(*args, current_user=current_user, **kwargs)
        return wrapper
    return decorator

# 使用示例
@app.get("/api/v1/admin/users")
@require_role("admin")
async def get_all_users(current_user: User = Depends(get_current_user)):
    """仅管理员可访问"""
    return get_users()

@app.post("/api/v1/classes")
@require_role("teacher")
async def create_class(class_data: ClassCreate, 
                       current_user: User = Depends(get_current_user)):
    """仅教师可创建班级"""
    return create_class_service(class_data, current_user.id)
```

2. **数据隔离**:
```python
def get_user_poetry(db: Session, user_id: UUID, poetry_id: UUID):
    """确保用户只能访问自己的诗词"""
    poetry = db.query(Poetry).filter(
        Poetry.id == poetry_id,
        Poetry.user_id == user_id
    ).first()
    
    if not poetry:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Poetry not found or access denied"
        )
    
    return poetry

def get_class_students(db: Session, class_id: UUID, teacher_id: UUID):
    """确保教师只能查看自己班级的学生"""
    class_obj = db.query(Class).filter(
        Class.id == class_id,
        Class.teacher_id == teacher_id
    ).first()
    
    if not class_obj:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Class not found or access denied"
        )
    
    return get_students_by_class(db, class_id)
```

### 速率限制

```python
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded

limiter = Limiter(key_func=get_remote_address)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

@app.post("/api/v1/auth/login")
@limiter.limit("5/minute")
async def login(request: Request, credentials: LoginCredentials):
    """登录接口限制每分钟5次"""
    return authenticate_user(credentials)

@app.post("/api/v1/teaching-materials")
@limiter.limit("10/hour")
async def generate_material(request: Request, 
                           material_request: MaterialRequest,
                           current_user: User = Depends(get_current_user)):
    """AI生成限制每小时10次"""
    return trigger_material_generation(material_request, current_user.id)
```

## 总结

本设计文档详细描述了《诗词里的山河古诗文AI教辅备课平台》的系统架构、核心模块、数据模型、错误处理、测试策略、部署方案和安全机制。

**核心设计亮点**:

1. **多AI服务商适配器架构**: 通过适配器模式实现多服务商的灵活集成和智能调度
2. **异步任务处理**: 使用Celery处理耗时的AI任务，保证系统响应性
3. **实时通信**: WebSocket实现任务进度的实时推送
4. **完善的权限控制**: 基于角色的访问控制和数据隔离
5. **高可用部署**: Docker容器化部署，支持水平扩展
6. **全面的测试覆盖**: 单元测试、集成测试、E2E测试和性能测试

该设计方案能够满足教师备课、学生学习、班级管理等核心需求，同时具备良好的扩展性和可维护性。
