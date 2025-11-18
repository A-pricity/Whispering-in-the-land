# 诗词里的山河古诗文AI教辅备课平台 - 应用Idea与实现方案

## 目录

1. [应用Idea详解](#应用idea详解)
2. [实现步骤](#实现步骤)
3. [预期效果](#预期效果)
4. [可能遇到的问题及解决方案](#可能遇到的问题及解决方案)

---

## 应用Idea详解

### 项目概述

**诗词里的山河古诗文AI教辅备课平台**是一个面向古诗文教师和学生的智能教学辅助系统。通过集成多个AI服务商的能力，平台实现了从教学大纲分析、教学资源生成、在线测验到学情监控的完整教学闭环。

### 核心价值主张

#### 解决的痛点

**教师端痛点:**
- **备课耗时长**: 传统备课需要查阅大量资料，编写教案、制作课件，耗时3-5小时
- **资源质量参差**: 网络资源质量不一，需要大量筛选和整理
- **重复性工作多**: 每学期相似内容需要重新准备
- **学情难以掌握**: 传统批改作业耗时，难以及时了解每个学生的掌握情况
- **个性化教学难**: 无法针对不同学生的薄弱点提供针对性指导

**学生端痛点:**
- **错题整理繁琐**: 手工整理错题本费时费力
- **缺乏即时反馈**: 作业批改周期长，错过最佳学习时机
- **学习动力不足**: 传统学习方式枯燥，缺乏激励机制
- **复习效率低**: 不知道重点复习哪些内容


### 创新解决方案

#### 1. 多AI服务商智能调度系统

**创新点:**
- 支持魔搭（ModelScope）、智谱AI（Zhipu）、OpenAI等多个服务商
- 用户可为不同功能配置不同服务商（如文本生成用智谱，图像生成用魔搭）
- 一键切换激活的服务商，无需修改代码
- 自动故障转移，某个服务商失败时可快速切换

**价值:**
- **成本优化**: 根据预算选择性价比最高的服务商
- **效果优化**: 不同任务选择最擅长的服务商
- **稳定性保障**: 避免单点故障，确保服务连续性
- **灵活扩展**: 新增服务商只需实现适配器接口

**技术实现:**
```
用户配置 → API密钥管理 → 适配器工厂 → 统一调用接口
         ↓
    加密存储 → 激活管理 → 智能调度 → 任务执行
```

#### 2. 智能大纲解析与资源自动生成

**创新点:**
- 上传教学大纲文档（Word/PDF/Markdown/TXT）
- AI自动提取诗词列表（标题、作者、朝代、内容）
- 智能识别学段（小学/初中/高中）和教材版本
- 一键将提取的诗词批量添加到个人诗词库

**工作流程:**
```
上传大纲 → 文档解析 → AI分析 → 提取诗词 → 确认入库
   ↓          ↓          ↓         ↓         ↓
 格式检查   文本提取   结构化    去重检查   关联大纲
```

**价值:**
- 将3-5小时的手工整理工作缩短到5分钟
- 自动化程度高，减少人工错误
- 支持多种文档格式，适应不同教师习惯


#### 3. 一键生成多类型教学材料

**支持的材料类型:**
1. **诗歌鉴赏**: 整体赏析、艺术价值、文学地位
2. **意象分析**: 诗中意象解读、象征意义、情感表达
3. **写作背景**: 历史背景、作者生平、创作缘由
4. **艺术手法**: 修辞手法、表现手法、结构特点
5. **主题思想**: 中心思想、情感主题、哲理内涵

**生成流程:**
```
选择诗词 → 选择类型 → 提交任务 → AI生成 → 实时推送进度
    ↓                                    ↓
 诗词信息                            保存结果 → 支持编辑/重新生成
```

**特色功能:**
- **异步处理**: 不阻塞用户操作，可同时生成多个材料
- **实时进度**: WebSocket推送任务状态（待处理→执行中→已完成）
- **质量保障**: 支持重新生成，可多次尝试获得最佳结果
- **可编辑性**: 生成后支持人工编辑完善

**价值:**
- 单个材料生成时间30-60秒，传统方式需30-60分钟
- 提供多角度教学视角，丰富教学内容
- 标准化输出格式，便于整理和分享

#### 4. 智能练习题生成系统

**支持的题型:**
- **选择题**: 单选、多选，自动生成4个选项
- **填空题**: 关键词挖空，考查记忆和理解
- **简答题**: 开放性问题，考查分析能力

**生成策略:**
- 根据诗词内容自动设计考点
- 难度分级（基础/中等/困难）
- 避免重复，确保题目多样性
- 自动生成标准答案和详细解析

**批量生成:**
```
选择诗词 → 设置题型和数量 → AI批量生成 → 人工审核 → 加入题库
    ↓                              ↓
 (可选多首)                    (支持编辑/删除)
```

**价值:**
- 10道题生成时间2-3分钟，传统方式需1-2小时
- 题目质量稳定，覆盖多个知识点
- 支持组卷，快速创建测验


#### 5. 智能批改与错题本系统

**批改机制:**

**客观题（选择题、填空题）:**
- 即时自动批改，秒级返回结果
- 精确匹配答案，支持多种答案格式
- 自动统计正确率

**主观题（简答题）:**
- AI智能评分，考虑答案要点完整性
- 生成评分依据和改进建议
- 教师可人工复核调整分数

**错题本功能:**
```
答错题目 → 自动收录 → AI生成解析 → 标记掌握状态 → 专项练习
    ↓          ↓           ↓            ↓            ↓
 记录答案   去重处理   详细讲解    复习提醒    针对性训练
```

**特色:**
- **自动化**: 无需手工整理，答错即收录
- **智能解析**: AI生成错因分析和解题思路
- **多维筛选**: 按诗词、题型、时间筛选错题
- **掌握追踪**: 标记已掌握，跟踪学习进度
- **专项练习**: 从错题本生成针对性练习

**价值:**
- 学生节省整理错题时间，提高复习效率
- 教师实时掌握学生薄弱点，精准教学
- AI解析质量高，帮助学生理解错误原因

#### 6. AI鼓励师系统

**创新点:**
- 根据学生测验成绩生成个性化鼓励语
- 调用AI图像生成服务创建配图
- 正面激励，增强学习动力

**生成逻辑:**
```
测验完成 → 分析成绩 → 生成鼓励文案 → 生成配图 → 展示给学生
    ↓          ↓            ↓             ↓          ↓
 得分/正确率  情感基调   符合年龄特点   视觉呈现   增强记忆
```

**鼓励策略:**
- **高分（90-100）**: 表扬优秀表现，鼓励保持
- **中等（70-89）**: 肯定进步，指出提升空间
- **及格（60-69）**: 鼓励努力，提供具体建议
- **不及格（<60）**: 温暖安慰，激发信心

**价值:**
- 增强学习趣味性和成就感
- 及时正向反馈，提升学习动力
- 个性化内容，避免千篇一律


#### 7. 实时学情监控系统

**班级整体数据:**
- 班级平均分趋势图
- 整体正确率统计
- 活跃度分析（完成练习人数、频率）
- 高频错题排行
- 知识点掌握热力图

**学生个人数据:**
- 答题记录时间线
- 每次测验得分曲线
- 错题统计（按诗词、题型分类）
- 知识点掌握雷达图
- 学习时长统计

**数据筛选:**
```
多维度筛选 → 数据可视化 → 导出报告
    ↓              ↓           ↓
按诗词/题型    图表展示    Excel/PDF
按时间范围    趋势分析    班级/个人
按学生分组    对比分析    定期汇报
```

**价值:**
- 教师精准掌握教学效果
- 数据驱动教学决策
- 及时发现学习问题
- 家长会汇报材料

#### 8. 成就系统

**成就类型:**
- **学习成就**: 完成首次测验、连续学习7天、累计答题100题
- **进步成就**: 成绩提升20分、错题本清空、正确率达90%
- **探索成就**: 学习10首诗词、完成所有题型、使用所有功能
- **社交成就**: 加入班级、帮助同学、获得教师表扬

**激励机制:**
- 解锁成就时弹窗祝贺
- 成就展示在个人主页
- 成就进度条提示
- 稀有成就特殊徽章

**价值:**
- 游戏化学习，增强趣味性
- 引导用户探索功能
- 提升用户粘性和活跃度

### 技术架构亮点

#### 1. 前后端分离架构

```
前端（Vue.js 3）          后端（FastAPI）
    ↓                         ↓
Element Plus UI      RESTful API + WebSocket
    ↓                         ↓
响应式设计           JWT认证授权
    ↓                         ↓
独立部署             水平扩展
```

**优势:**
- 前后端独立开发，提高效率
- 前端可部署到CDN，加速访问
- 后端支持多客户端（Web/移动端）
- 便于团队协作和维护


#### 2. 异步任务处理系统

```
FastAPI接收请求 → 创建Celery任务 → Worker执行 → Redis消息队列
       ↓                                    ↓              ↓
   返回任务ID                          AI调用        WebSocket推送
       ↓                                    ↓              ↓
   前端轮询/监听                        保存结果      实时更新UI
```

**技术选型:**
- **Celery**: 成熟的Python异步任务框架
- **Redis**: 作为消息代理和结果存储
- **WebSocket**: 实时推送任务进度

**优势:**
- 不阻塞主线程，提升响应速度
- 支持任务重试和失败处理
- 可水平扩展Worker数量
- 实时反馈，提升用户体验

#### 3. AI服务适配器模式

```python
# 统一接口
class AIServiceAdapter(ABC):
    def generate_text(prompt) -> str
    def generate_image(prompt) -> str
    def validate_api_key() -> bool

# 具体实现
ModelScopeAdapter → 魔搭API
ZhipuAdapter → 智谱API
OpenAIAdapter → OpenAI API

# 工厂创建
AIServiceFactory.create_adapter(provider, api_key)
```

**优势:**
- 统一调用接口，业务代码无需关心具体服务商
- 新增服务商只需实现适配器
- 便于测试和Mock
- 支持运行时切换服务商

#### 4. 数据库设计

**核心表:**
- `users`: 用户表（教师/学生/管理员）
- `classes`: 班级表
- `class_memberships`: 班级成员关系表
- `poetry`: 诗词表
- `api_keys`: API密钥表（加密存储）
- `teaching_materials`: 教学材料表
- `exercises`: 练习题表
- `quizzes`: 测验表
- `quiz_records`: 答题记录表
- `wrong_questions`: 错题本表
- `achievements`: 成就表

**性能优化:**
- 合理的索引设计（用户ID、班级ID、诗词ID等）
- PostgreSQL全文搜索（诗词内容检索）
- Redis缓存热点数据（用户信息、班级列表）
- 数据库连接池管理

#### 5. 容器化部署

```yaml
docker-compose.yml:
  - postgres: 数据库服务
  - redis: 缓存和消息队列
  - backend: FastAPI应用
  - celery-worker: 异步任务处理
  - celery-beat: 定时任务调度
  - nginx: 反向代理和静态文件服务
```

**优势:**
- 一键部署，降低运维成本
- 环境一致性，避免"在我机器上能跑"问题
- 便于扩展和升级
- 支持CI/CD自动化部署

---

## 实现步骤

### Phase 1: 基础架构搭建（2-3周）

#### Week 1: 开发环境与数据库

**任务清单:**
- [ ] 安装开发环境（Python 3.11+, PostgreSQL 14+, Redis 6+）
- [ ] 创建项目结构（backend/, frontend/, docs/）
- [ ] 配置Docker Compose开发环境
- [ ] 设计数据库ER图
- [ ] 使用SQLAlchemy定义数据模型
- [ ] 配置Alembic数据库迁移
- [ ] 创建初始迁移脚本

**交付物:**
- 可运行的开发环境
- 完整的数据库模型定义
- 数据库迁移脚本


#### Week 2-3: 用户认证与基础API

**任务清单:**
- [ ] 实现用户注册接口（密码bcrypt加密）
- [ ] 实现用户登录接口（JWT令牌生成）
- [ ] 实现JWT认证中间件
- [ ] 实现角色权限验证装饰器
- [ ] 实现用户信息查询接口
- [ ] 实现密码修改接口
- [ ] 编写API文档（Swagger）
- [ ] 编写单元测试

**技术要点:**
```python
# JWT配置
SECRET_KEY = "your-secret-key"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 1440  # 24小时

# 密码加密
from passlib.context import CryptContext
pwd_context = CryptContext(schemes=["bcrypt"])

# 权限验证
def require_role(role: str):
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            # 验证用户角色
            pass
        return wrapper
    return decorator
```

**交付物:**
- 完整的用户认证系统
- API文档（/docs）
- 测试覆盖率 > 80%

### Phase 2: 核心功能开发（4-6周）

#### Week 4: 班级管理模块

**任务清单:**
- [ ] 实现班级创建接口（生成6位邀请码）
- [ ] 实现班级列表查询接口
- [ ] 实现班级详情查询接口
- [ ] 实现学生加入申请接口
- [ ] 实现教师审核申请接口
- [ ] 实现学生移除接口
- [ ] 实现邀请码验证逻辑

**核心逻辑:**
```python
# 生成唯一邀请码
import random
import string

def generate_invite_code(length=6):
    while True:
        code = ''.join(random.choices(
            string.ascii_uppercase + string.digits, 
            k=length
        ))
        # 检查唯一性
        if not db.query(Class).filter_by(invite_code=code).first():
            return code
```

**交付物:**
- 完整的班级管理功能
- 教师端和学生端接口
- 测试用例

#### Week 5: API密钥管理模块

**任务清单:**
- [ ] 实现API密钥添加接口
- [ ] 实现密钥加密存储（AES-256）
- [ ] 实现密钥列表查询接口（脱敏显示）
- [ ] 实现密钥激活/停用接口
- [ ] 实现密钥删除接口
- [ ] 实现密钥验证功能

**加密实现:**
```python
from cryptography.fernet import Fernet

class APIKeyEncryption:
    def __init__(self, key: bytes):
        self.cipher = Fernet(key)
    
    def encrypt(self, api_key: str) -> str:
        return self.cipher.encrypt(api_key.encode()).decode()
    
    def decrypt(self, encrypted_key: str) -> str:
        return self.cipher.decrypt(encrypted_key.encode()).decode()
    
    def mask_key(self, api_key: str) -> str:
        # sk-abc123def456 -> sk-***456
        if len(api_key) > 10:
            return f"{api_key[:3]}***{api_key[-3:]}"
        return "***"
```

**交付物:**
- 安全的密钥管理系统
- 支持多服务商配置
- 密钥激活切换功能


#### Week 6: 诗词库管理模块

**任务清单:**
- [ ] 实现诗词创建接口
- [ ] 实现诗词列表查询接口（分页）
- [ ] 实现诗词详情查询接口
- [ ] 实现诗词更新接口
- [ ] 实现诗词删除接口
- [ ] 实现诗词搜索功能（标题、作者、内容）
- [ ] 实现诗词筛选功能（学段、教材版本）

**搜索实现:**
```python
# PostgreSQL全文搜索
from sqlalchemy import or_, func

def search_poetry(keyword: str, grade_level: str = None):
    query = db.query(Poetry)
    
    if keyword:
        query = query.filter(
            or_(
                Poetry.title.ilike(f"%{keyword}%"),
                Poetry.author.ilike(f"%{keyword}%"),
                Poetry.content.ilike(f"%{keyword}%")
            )
        )
    
    if grade_level:
        query = query.filter(Poetry.grade_level == grade_level)
    
    return query.all()
```

**交付物:**
- 完整的诗词CRUD功能
- 高效的搜索和筛选
- 分页支持

#### Week 7-8: AI服务适配器开发

**任务清单:**
- [ ] 设计AI服务适配器基类
- [ ] 实现魔搭（ModelScope）适配器
- [ ] 实现智谱AI（Zhipu）适配器
- [ ] 实现OpenAI适配器
- [ ] 实现适配器工厂类
- [ ] 实现AI任务调度器
- [ ] 实现错误处理和重试机制
- [ ] 编写适配器测试用例

**适配器示例:**
```python
class ModelScopeAdapter(AIServiceAdapter):
    def __init__(self, api_key: str):
        self.api_key = api_key
        self.base_url = "https://api.modelscope.cn/v1"
    
    def generate_text(self, prompt: str, **kwargs) -> str:
        try:
            response = requests.post(
                f"{self.base_url}/chat/completions",
                headers={"Authorization": f"Bearer {self.api_key}"},
                json={
                    "model": "qwen-turbo",
                    "messages": [{"role": "user", "content": prompt}],
                    **kwargs
                },
                timeout=30
            )
            response.raise_for_status()
            return response.json()["choices"][0]["message"]["content"]
        except Exception as e:
            logger.error(f"ModelScope API error: {e}")
            raise AIServiceError(f"生成失败: {str(e)}")
```

**交付物:**
- 3个主流服务商适配器
- 统一的调用接口
- 完善的错误处理

#### Week 9: Celery异步任务系统

**任务清单:**
- [ ] 配置Celery和Redis
- [ ] 实现任务状态管理
- [ ] 实现WebSocket连接管理器
- [ ] 实现Redis Pub/Sub消息推送
- [ ] 实现任务进度更新机制
- [ ] 实现任务失败重试策略
- [ ] 配置Celery Beat定时任务

**Celery配置:**
```python
# celery_config.py
from celery import Celery

celery_app = Celery(
    "poetry_platform",
    broker="redis://localhost:6379/0",
    backend="redis://localhost:6379/1"
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="Asia/Shanghai",
    enable_utc=True,
    task_track_started=True,
    task_time_limit=600,  # 10分钟超时
    task_soft_time_limit=540,  # 9分钟软超时
    worker_prefetch_multiplier=1,
    worker_max_tasks_per_child=100
)
```

**WebSocket管理器:**
```python
class ConnectionManager:
    def __init__(self):
        self.active_connections: Dict[str, Set[WebSocket]] = {}
    
    async def connect(self, websocket: WebSocket, user_id: str):
        await websocket.accept()
        if user_id not in self.active_connections:
            self.active_connections[user_id] = set()
        self.active_connections[user_id].add(websocket)
        logger.info(f"User {user_id} connected")
    
    async def send_personal_message(self, message: dict, user_id: str):
        if user_id in self.active_connections:
            disconnected = set()
            for connection in self.active_connections[user_id]:
                try:
                    await connection.send_json(message)
                except Exception as e:
                    logger.error(f"Send message failed: {e}")
                    disconnected.add(connection)
            
            # 清理断开的连接
            self.active_connections[user_id] -= disconnected
```

**交付物:**
- 可运行的Celery Worker
- WebSocket实时通信
- 任务状态追踪系统


### Phase 3: AI功能实现（3-4周）

#### Week 10: 教学大纲解析

**任务清单:**
- [ ] 实现文件上传接口（支持多种格式）
- [ ] 实现文档解析器（docx/pdf/md/txt）
- [ ] 实现大纲分析Celery任务
- [ ] 设计诗词提取Prompt
- [ ] 实现诗词信息结构化
- [ ] 实现诗词去重逻辑
- [ ] 实现批量入库功能

**文档解析:**
```python
import docx
import PyPDF2
import markdown

class DocumentParser:
    @staticmethod
    def parse_docx(file_path: str) -> str:
        doc = docx.Document(file_path)
        return "\n".join([para.text for para in doc.paragraphs])
    
    @staticmethod
    def parse_pdf(file_path: str) -> str:
        with open(file_path, 'rb') as file:
            reader = PyPDF2.PdfReader(file)
            return "\n".join([page.extract_text() for page in reader.pages])
    
    @staticmethod
    def parse_markdown(file_path: str) -> str:
        with open(file_path, 'r', encoding='utf-8') as file:
            return markdown.markdown(file.read())
```

**Prompt设计:**
```python
SYLLABUS_ANALYSIS_PROMPT = """
请分析以下教学大纲，提取其中的古诗词信息。

大纲内容：
{syllabus_content}

请按以下JSON格式返回：
{{
  "poetry_list": [
    {{
      "title": "诗词标题",
      "author": "作者",
      "dynasty": "朝代",
      "content": "完整诗词内容",
      "grade_level": "小学/初中/高中",
      "textbook_version": "教材版本"
    }}
  ]
}}

注意：
1. 只提取古诗词，不包括现代诗歌
2. 内容必须完整，包含所有诗句
3. 朝代使用标准名称（如"唐"、"宋"）
4. 如果大纲中未明确学段，根据诗词难度推断
"""
```

**交付物:**
- 支持多格式文档上传
- 准确的诗词提取功能
- 异步处理和进度推送

#### Week 11: 教学材料生成

**任务清单:**
- [ ] 设计5种教学材料Prompt模板
- [ ] 实现教学材料生成Celery任务
- [ ] 实现材料保存和关联
- [ ] 实现材料查询接口
- [ ] 实现材料编辑接口
- [ ] 实现材料导出功能（Word/PDF）

**Prompt模板示例:**
```python
MATERIAL_PROMPTS = {
    "appreciation": """
请为以下古诗词撰写详细的诗歌鉴赏：

诗词：《{title}》
作者：{author}（{dynasty}）
内容：
{content}

请从以下角度进行鉴赏：
1. 整体意境和情感基调
2. 艺术价值和文学地位
3. 对后世的影响
4. 适合的教学重点

要求：
- 语言优美，适合教学使用
- 深入浅出，学生易于理解
- 字数800-1200字
""",
    
    "imagery_analysis": """
请分析以下古诗词中的意象：

诗词：《{title}》
作者：{author}（{dynasty}）
内容：
{content}

请详细分析：
1. 诗中出现的主要意象
2. 每个意象的象征意义
3. 意象之间的关联和呼应
4. 意象如何表达作者情感

要求：
- 分析深入，有理有据
- 结合诗句具体说明
- 字数600-1000字
"""
}
```

**交付物:**
- 5种教学材料生成功能
- 高质量的Prompt模板
- 材料管理和导出功能


#### Week 12: 练习题生成

**任务清单:**
- [ ] 设计选择题生成Prompt
- [ ] 设计填空题生成Prompt
- [ ] 设计简答题生成Prompt
- [ ] 实现练习题生成Celery任务
- [ ] 实现题目解析和结构化
- [ ] 实现题目保存和关联
- [ ] 实现题目编辑接口
- [ ] 实现题目删除接口

**选择题Prompt:**
```python
CHOICE_QUESTION_PROMPT = """
请为以下古诗词生成{count}道选择题：

诗词：《{title}》
作者：{author}（{dynasty}）
内容：
{content}

要求：
1. 题目类型：单选题
2. 每题4个选项（A/B/C/D）
3. 考查内容包括：诗词理解、作者背景、艺术手法、情感主题
4. 难度适中，符合{grade_level}学段
5. 提供正确答案和详细解析

请按以下JSON格式返回：
{{
  "questions": [
    {{
      "question_text": "题目内容",
      "options": {{
        "A": "选项A",
        "B": "选项B",
        "C": "选项C",
        "D": "选项D"
      }},
      "correct_answer": "A",
      "explanation": "详细解析"
    }}
  ]
}}
"""

FILL_BLANK_PROMPT = """
请为以下古诗词生成{count}道填空题：

诗词：《{title}》
内容：
{content}

要求：
1. 挖空关键词或诗句
2. 考查记忆和理解
3. 提供标准答案
4. 难度递进

格式：
{{
  "questions": [
    {{
      "question_text": "诗句：春眠不觉晓，____。",
      "correct_answer": "处处闻啼鸟",
      "explanation": "这是《春晓》的第二句..."
    }}
  ]
}}
"""
```

**题目解析器:**
```python
import json
import re

class ExerciseParser:
    @staticmethod
    def parse_ai_response(response: str, question_type: str) -> list:
        """解析AI返回的题目JSON"""
        try:
            # 提取JSON部分
            json_match = re.search(r'\{.*\}', response, re.DOTALL)
            if json_match:
                data = json.loads(json_match.group())
                questions = data.get("questions", [])
                
                # 验证和标准化
                validated = []
                for q in questions:
                    if ExerciseParser.validate_question(q, question_type):
                        validated.append(q)
                
                return validated
        except Exception as e:
            logger.error(f"Parse exercise failed: {e}")
            return []
    
    @staticmethod
    def validate_question(question: dict, question_type: str) -> bool:
        """验证题目格式"""
        required_fields = ["question_text", "correct_answer", "explanation"]
        
        if question_type == "choice":
            required_fields.append("options")
            if "options" in question:
                if len(question["options"]) != 4:
                    return False
        
        return all(field in question for field in required_fields)
```

**交付物:**
- 3种题型生成功能
- 智能题目解析
- 题目质量验证

#### Week 13: 智能批改系统

**任务清单:**
- [ ] 实现测验创建接口（组卷）
- [ ] 实现答题提交接口
- [ ] 实现客观题自动批改
- [ ] 实现主观题AI批改
- [ ] 实现错题自动收录
- [ ] 实现AI错题解析生成
- [ ] 实现成绩统计和分析
- [ ] 实现AI鼓励师功能

**批改逻辑:**
```python
class QuizGrader:
    def __init__(self, ai_scheduler: AITaskScheduler):
        self.ai_scheduler = ai_scheduler
    
    async def grade_quiz(self, quiz_id: UUID, answers: list, user_id: UUID):
        """批改测验"""
        results = []
        correct_count = 0
        
        for answer_data in answers:
            question = await self.get_question(answer_data['question_id'])
            
            # 根据题型选择批改方式
            if question.question_type in ['choice', 'fill_blank']:
                is_correct = self.grade_objective(question, answer_data['answer'])
            else:
                is_correct = await self.grade_subjective(
                    question, answer_data['answer'], user_id
                )
            
            if is_correct:
                correct_count += 1
            else:
                # 加入错题本
                await self.add_to_wrong_book(user_id, question, answer_data['answer'])
                # 生成解析
                explanation = await self.generate_explanation(
                    question, answer_data['answer'], user_id
                )
            
            results.append({
                'question_id': str(question.id),
                'is_correct': is_correct,
                'explanation': explanation if not is_correct else None
            })
        
        # 计算成绩
        score = (correct_count / len(answers)) * 100
        
        # 保存记录
        await self.save_quiz_record(quiz_id, user_id, score, results)
        
        # 生成鼓励
        encouragement = await self.generate_encouragement(score, user_id)
        
        return {
            'score': score,
            'correct_count': correct_count,
            'total_questions': len(answers),
            'results': results,
            'encouragement': encouragement
        }
    
    async def grade_subjective(self, question, answer: str, user_id: UUID) -> bool:
        """AI批改主观题"""
        adapter = self.ai_scheduler.get_active_adapter(user_id, 'text_generation')
        
        prompt = f"""
请判断以下答案是否正确，并给出评分（0-10分）：

题目：{question.question_text}
标准答案：{question.correct_answer}
学生答案：{answer}

评分标准：
- 8-10分：答案完整准确，要点齐全
- 6-7分：答案基本正确，有部分遗漏
- 4-5分：答案部分正确，理解有偏差
- 0-3分：答案错误或答非所问

请返回JSON格式：
{{
  "score": 8,
  "is_correct": true,
  "feedback": "评价和建议"
}}
"""
        
        response = await adapter.generate_text(prompt)
        result = json.loads(response)
        
        return result['score'] >= 6  # 6分及以上算正确
```

**AI鼓励师:**
```python
async def generate_encouragement(self, score: float, user_id: UUID) -> dict:
    """生成个性化鼓励"""
    adapter = self.ai_scheduler.get_active_adapter(user_id, 'text_generation')
    
    # 根据分数确定基调
    if score >= 90:
        tone = "热烈祝贺，表扬优秀表现"
    elif score >= 70:
        tone = "肯定进步，鼓励继续努力"
    elif score >= 60:
        tone = "温和鼓励，提供改进建议"
    else:
        tone = "温暖安慰，激发学习信心"
    
    text_prompt = f"""
请为一位得分{score}分的学生生成鼓励语。

要求：
- 基调：{tone}
- 字数：50-100字
- 语言：温暖、正面、有感染力
- 适合中学生年龄特点
"""
    
    encouragement_text = await adapter.generate_text(text_prompt)
    
    # 生成配图
    image_adapter = self.ai_scheduler.get_active_adapter(user_id, 'image_generation')
    image_prompt = f"温暖鼓励的插画，{tone}，适合学生，卡通风格"
    image_url = await image_adapter.generate_image(image_prompt)
    
    return {
        'text': encouragement_text,
        'image_url': image_url
    }
```

**交付物:**
- 完整的测验批改系统
- 智能主观题评分
- 错题本自动管理
- AI鼓励师功能


### Phase 4: 前端开发（4-5周）

#### Week 14-15: 教师端界面

**任务清单:**
- [ ] 搭建Vue 3 + Vite项目
- [ ] 配置Element Plus UI库
- [ ] 实现用户登录/注册页面
- [ ] 实现教师工作台首页
- [ ] 实现班级管理页面
  - 班级列表
  - 创建班级
  - 班级详情
  - 学生管理
  - 申请审核
- [ ] 实现诗词库管理页面
  - 诗词列表（搜索、筛选、分页）
  - 添加/编辑诗词
  - 诗词详情
- [ ] 实现教学大纲页面
  - 上传大纲
  - 大纲列表
  - 分析进度
  - 诗词确认
- [ ] 实现AI内容生成页面
  - 教学材料生成
  - 练习题生成
  - 课程设计生成
  - 任务进度显示
- [ ] 实现学情监控页面
  - 班级统计图表
  - 学生列表
  - 学生详情
  - 数据导出

**技术栈:**
```javascript
// 核心依赖
{
  "vue": "^3.3.0",
  "vue-router": "^4.2.0",
  "pinia": "^2.1.0",  // 状态管理
  "element-plus": "^2.3.0",
  "axios": "^1.4.0",
  "echarts": "^5.4.0",  // 图表
  "socket.io-client": "^4.6.0"  // WebSocket
}
```

**状态管理示例:**
```javascript
// stores/user.js
import { defineStore } from 'pinia'

export const useUserStore = defineStore('user', {
  state: () => ({
    user: null,
    token: localStorage.getItem('token') || null
  }),
  
  getters: {
    isAuthenticated: (state) => !!state.token,
    isTeacher: (state) => state.user?.role === 'teacher'
  },
  
  actions: {
    async login(username, password) {
      const response = await axios.post('/api/v1/auth/login', {
        username,
        password
      })
      this.token = response.data.access_token
      this.user = response.data.user
      localStorage.setItem('token', this.token)
    },
    
    logout() {
      this.token = null
      this.user = null
      localStorage.removeItem('token')
    }
  }
})
```

**WebSocket集成:**
```javascript
// utils/websocket.js
import { io } from 'socket.io-client'

class WebSocketManager {
  constructor() {
    this.socket = null
    this.listeners = new Map()
  }
  
  connect(userId) {
    this.socket = io(`ws://localhost:8000/ws/${userId}`, {
      transports: ['websocket']
    })
    
    this.socket.on('connect', () => {
      console.log('WebSocket connected')
    })
    
    this.socket.on('task_update', (data) => {
      this.notifyListeners('task_update', data)
    })
  }
  
  on(event, callback) {
    if (!this.listeners.has(event)) {
      this.listeners.set(event, [])
    }
    this.listeners.get(event).push(callback)
  }
  
  notifyListeners(event, data) {
    const callbacks = this.listeners.get(event) || []
    callbacks.forEach(cb => cb(data))
  }
}

export default new WebSocketManager()
```

**交付物:**
- 完整的教师端界面
- 响应式设计
- WebSocket实时更新

#### Week 16-17: 学生端界面

**任务清单:**
- [ ] 实现学生工作台首页
- [ ] 实现班级加入页面
- [ ] 实现我的班级页面
- [ ] 实现在线答题页面
  - 题目展示
  - 答案提交
  - 倒计时
  - 自动保存
- [ ] 实现测验结果页面
  - 成绩展示
  - 答题详情
  - AI鼓励展示
- [ ] 实现错题本页面
  - 错题列表
  - 筛选功能
  - 错题详情
  - 掌握标记
- [ ] 实现个人中心页面
  - 个人信息
  - 学习统计
  - 成就展示

**答题页面示例:**
```vue
<template>
  <div class="quiz-page">
    <div class="quiz-header">
      <h2>{{ poetry.title }}</h2>
      <div class="timer">
        <el-icon><Timer /></el-icon>
        剩余时间: {{ formatTime(remainingTime) }}
      </div>
    </div>
    
    <div class="questions">
      <div v-for="(question, index) in questions" :key="question.id" class="question-item">
        <h3>{{ index + 1 }}. {{ question.question_text }}</h3>
        
        <!-- 选择题 -->
        <el-radio-group v-if="question.question_type === 'choice'" 
                        v-model="answers[question.id]">
          <el-radio v-for="(text, key) in question.options" 
                    :key="key" :label="key">
            {{ key }}. {{ text }}
          </el-radio>
        </el-radio-group>
        
        <!-- 填空题 -->
        <el-input v-else-if="question.question_type === 'fill_blank'"
                  v-model="answers[question.id]"
                  placeholder="请输入答案" />
        
        <!-- 简答题 -->
        <el-input v-else
                  v-model="answers[question.id]"
                  type="textarea"
                  :rows="4"
                  placeholder="请输入答案" />
      </div>
    </div>
    
    <div class="quiz-footer">
      <el-button @click="saveProgress">保存进度</el-button>
      <el-button type="primary" @click="submitQuiz">提交答案</el-button>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, onUnmounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'

const route = useRoute()
const router = useRouter()

const questions = ref([])
const answers = ref({})
const remainingTime = ref(3600) // 60分钟
let timer = null

onMounted(async () => {
  await loadQuiz()
  startTimer()
  // 自动保存
  setInterval(saveProgress, 60000) // 每分钟保存
})

onUnmounted(() => {
  if (timer) clearInterval(timer)
})

const startTimer = () => {
  timer = setInterval(() => {
    remainingTime.value--
    if (remainingTime.value <= 0) {
      submitQuiz()
    }
  }, 1000)
}

const formatTime = (seconds) => {
  const mins = Math.floor(seconds / 60)
  const secs = seconds % 60
  return `${mins}:${secs.toString().padStart(2, '0')}`
}

const submitQuiz = async () => {
  try {
    const response = await axios.post(`/api/v1/quizzes/${route.params.id}/submit`, {
      answers: Object.entries(answers.value).map(([question_id, answer]) => ({
        question_id,
        answer
      }))
    })
    
    ElMessage.success('提交成功！')
    router.push(`/quiz-result/${response.data.record_id}`)
  } catch (error) {
    ElMessage.error('提交失败，请重试')
  }
}
</script>
```

**交付物:**
- 完整的学生端界面
- 流畅的答题体验
- 自动保存功能

#### Week 18: 管理端界面

**任务清单:**
- [ ] 实现管理员登录页面
- [ ] 实现用户管理页面
  - 用户列表
  - 角色修改
  - 密码重置
  - 用户删除
- [ ] 实现成就管理页面
  - 成就列表
  - 创建成就
  - 编辑成就
- [ ] 实现系统配置页面
  - 学段管理
  - 教材版本管理
- [ ] 实现数据统计页面
  - 用户统计
  - 使用统计
  - AI调用统计

**交付物:**
- 完整的管理端界面
- 数据可视化
- 系统配置功能


### Phase 5: 测试与优化（2-3周）

#### Week 19: 测试

**任务清单:**
- [ ] 编写单元测试
  - 模型测试
  - API接口测试
  - 业务逻辑测试
- [ ] 编写集成测试
  - 用户认证流程
  - 班级管理流程
  - AI生成流程
  - 测验批改流程
- [ ] 前端测试
  - 组件测试
  - E2E测试
- [ ] 性能测试
  - 压力测试
  - 并发测试
  - 响应时间测试
- [ ] 安全测试
  - SQL注入测试
  - XSS攻击测试
  - CSRF测试
  - 权限测试

**测试框架:**
```python
# 后端测试 - pytest
import pytest
from fastapi.testclient import TestClient
from main import app

client = TestClient(app)

def test_register():
    response = client.post("/api/v1/auth/register", json={
        "username": "test_teacher",
        "email": "teacher@test.com",
        "password": "Test123456",
        "role": "teacher"
    })
    assert response.status_code == 200
    assert "id" in response.json()

def test_login():
    response = client.post("/api/v1/auth/login", json={
        "username": "test_teacher",
        "password": "Test123456"
    })
    assert response.status_code == 200
    assert "access_token" in response.json()

@pytest.fixture
def auth_headers():
    # 登录获取token
    response = client.post("/api/v1/auth/login", json={
        "username": "test_teacher",
        "password": "Test123456"
    })
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}

def test_create_class(auth_headers):
    response = client.post("/api/v1/classes", 
        headers=auth_headers,
        json={
            "name": "测试班级",
            "description": "这是一个测试班级"
        }
    )
    assert response.status_code == 200
    assert "invite_code" in response.json()
```

**性能测试:**
```python
# 使用locust进行压力测试
from locust import HttpUser, task, between

class PoetryPlatformUser(HttpUser):
    wait_time = between(1, 3)
    
    def on_start(self):
        # 登录
        response = self.client.post("/api/v1/auth/login", json={
            "username": "test_user",
            "password": "password"
        })
        self.token = response.json()["access_token"]
        self.headers = {"Authorization": f"Bearer {self.token}"}
    
    @task(3)
    def view_poetry_list(self):
        self.client.get("/api/v1/poetry", headers=self.headers)
    
    @task(2)
    def view_poetry_detail(self):
        self.client.get("/api/v1/poetry/1", headers=self.headers)
    
    @task(1)
    def create_quiz(self):
        self.client.post("/api/v1/quizzes", 
            headers=self.headers,
            json={"poetry_id": "1", "question_count": 10}
        )
```

**交付物:**
- 测试覆盖率 > 80%
- 性能测试报告
- 安全测试报告

#### Week 20-21: 优化

**数据库优化:**
```sql
-- 创建索引
CREATE INDEX idx_user_username ON users(username);
CREATE INDEX idx_user_email ON users(email);
CREATE INDEX idx_class_teacher ON classes(teacher_id);
CREATE INDEX idx_poetry_user ON poetry(user_id);
CREATE INDEX idx_poetry_title ON poetry(title);
CREATE INDEX idx_exercise_poetry ON exercises(poetry_id);
CREATE INDEX idx_quiz_user ON quizzes(user_id);
CREATE INDEX idx_wrong_question_user ON wrong_questions(user_id);

-- 创建复合索引
CREATE INDEX idx_class_membership_class_student 
ON class_memberships(class_id, student_id);

CREATE INDEX idx_api_key_user_provider 
ON api_keys(user_id, provider, function_type);

-- 全文搜索索引
CREATE INDEX idx_poetry_content_fts 
ON poetry USING gin(to_tsvector('chinese', content));
```

**缓存策略:**
```python
import redis
from functools import wraps
import json

redis_client = redis.Redis(host='localhost', port=6379, db=0)

def cache_result(expire=300):
    """缓存装饰器"""
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            # 生成缓存key
            cache_key = f"{func.__name__}:{json.dumps(args)}:{json.dumps(kwargs)}"
            
            # 尝试从缓存获取
            cached = redis_client.get(cache_key)
            if cached:
                return json.loads(cached)
            
            # 执行函数
            result = await func(*args, **kwargs)
            
            # 存入缓存
            redis_client.setex(cache_key, expire, json.dumps(result))
            
            return result
        return wrapper
    return decorator

# 使用示例
@cache_result(expire=600)  # 缓存10分钟
async def get_poetry_list(user_id: str, page: int = 1):
    # 查询数据库
    pass
```

**API优化:**
```python
# 使用异步数据库查询
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine

async_engine = create_async_engine(
    "postgresql+asyncpg://user:pass@localhost/db",
    echo=False,
    pool_size=20,
    max_overflow=40
)

# 批量查询优化
from sqlalchemy.orm import selectinload

async def get_classes_with_students(teacher_id: UUID):
    """一次查询获取班级和学生信息"""
    async with AsyncSession(async_engine) as session:
        result = await session.execute(
            select(Class)
            .options(selectinload(Class.memberships).selectinload(ClassMembership.student))
            .filter(Class.teacher_id == teacher_id)
        )
        return result.scalars().all()
```

**前端优化:**
```javascript
// 路由懒加载
const routes = [
  {
    path: '/teacher',
    component: () => import('@/views/teacher/Layout.vue'),
    children: [
      {
        path: 'classes',
        component: () => import('@/views/teacher/Classes.vue')
      },
      {
        path: 'poetry',
        component: () => import('@/views/teacher/Poetry.vue')
      }
    ]
  }
]

// 虚拟滚动（大列表优化）
import { useVirtualList } from '@vueuse/core'

const { list, containerProps, wrapperProps } = useVirtualList(
  poetryList,
  { itemHeight: 80 }
)

// 防抖搜索
import { debounce } from 'lodash-es'

const searchPoetry = debounce(async (keyword) => {
  const result = await api.searchPoetry(keyword)
  poetryList.value = result
}, 300)
```

**交付物:**
- 数据库查询优化
- Redis缓存实现
- 前端性能优化
- API响应时间 < 200ms

### Phase 6: 部署上线（1-2周）

#### Week 22: 生产环境部署

**任务清单:**
- [ ] 配置生产环境变量
- [ ] 配置HTTPS证书（Let's Encrypt）
- [ ] 配置Nginx反向代理
- [ ] 配置Docker Compose生产环境
- [ ] 配置数据库备份策略
- [ ] 配置日志收集（ELK/Loki）
- [ ] 配置监控告警（Prometheus + Grafana）
- [ ] 配置CI/CD流程（GitHub Actions）

**Nginx配置:**
```nginx
# /etc/nginx/sites-available/poetry-platform
upstream backend {
    server 127.0.0.1:8000;
}

server {
    listen 80;
    server_name poetry-platform.com;
    return 301 https://$server_name$request_uri;
}

server {
    listen 443 ssl http2;
    server_name poetry-platform.com;
    
    ssl_certificate /etc/letsencrypt/live/poetry-platform.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/poetry-platform.com/privkey.pem;
    
    # 前端静态文件
    location / {
        root /var/www/poetry-platform/dist;
        try_files $uri $uri/ /index.html;
    }
    
    # API代理
    location /api {
        proxy_pass http://backend;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
    
    # WebSocket代理
    location /ws {
        proxy_pass http://backend;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_set_header Host $host;
    }
    
    # 文件上传大小限制
    client_max_body_size 50M;
}
```

**Docker Compose生产配置:**
```yaml
version: '3.8'

services:
  postgres:
    image: postgres:14
    environment:
      POSTGRES_DB: ${DB_NAME}
      POSTGRES_USER: ${DB_USER}
      POSTGRES_PASSWORD: ${DB_PASSWORD}
    volumes:
      - postgres_data:/var/lib/postgresql/data
      - ./backups:/backups
    restart: always
    
  redis:
    image: redis:6-alpine
    command: redis-server --appendonly yes
    volumes:
      - redis_data:/data
    restart: always
    
  backend:
    build: ./backend
    environment:
      - DATABASE_URL=${DATABASE_URL}
      - REDIS_URL=${REDIS_URL}
      - SECRET_KEY=${SECRET_KEY}
      - DEBUG=False
    depends_on:
      - postgres
      - redis
    restart: always
    
  celery-worker:
    build: ./backend
    command: celery -A tasks.celery_app worker --loglevel=info --concurrency=4
    environment:
      - DATABASE_URL=${DATABASE_URL}
      - REDIS_URL=${REDIS_URL}
    depends_on:
      - postgres
      - redis
    restart: always
    deploy:
      replicas: 2
    
  celery-beat:
    build: ./backend
    command: celery -A tasks.celery_app beat --loglevel=info
    environment:
      - DATABASE_URL=${DATABASE_URL}
      - REDIS_URL=${REDIS_URL}
    depends_on:
      - postgres
      - redis
    restart: always

volumes:
  postgres_data:
  redis_data:
```

**CI/CD配置:**
```yaml
# .github/workflows/deploy.yml
name: Deploy to Production

on:
  push:
    branches: [ main ]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - name: Set up Python
        uses: actions/setup-python@v4
        with:
          python-version: '3.11'
      - name: Install dependencies
        run: |
          cd backend
          pip install -r requirements.txt
      - name: Run tests
        run: |
          cd backend
          pytest --cov=. --cov-report=xml
      - name: Upload coverage
        uses: codecov/codecov-action@v3
  
  deploy:
    needs: test
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - name: Deploy to server
        uses: appleboy/ssh-action@master
        with:
          host: ${{ secrets.SERVER_HOST }}
          username: ${{ secrets.SERVER_USER }}
          key: ${{ secrets.SSH_PRIVATE_KEY }}
          script: |
            cd /var/www/poetry-platform
            git pull origin main
            docker-compose down
            docker-compose up -d --build
            docker-compose exec backend alembic upgrade head
```

**数据库备份脚本:**
```bash
#!/bin/bash
# backup.sh

BACKUP_DIR="/backups"
DATE=$(date +%Y%m%d_%H%M%S)
BACKUP_FILE="$BACKUP_DIR/poetry_platform_$DATE.sql"

# 备份数据库
docker-compose exec -T postgres pg_dump -U $DB_USER $DB_NAME > $BACKUP_FILE

# 压缩备份文件
gzip $BACKUP_FILE

# 删除7天前的备份
find $BACKUP_DIR -name "*.sql.gz" -mtime +7 -delete

echo "Backup completed: $BACKUP_FILE.gz"
```

**交付物:**
- 生产环境部署完成
- HTTPS配置
- 自动化部署流程
- 备份和监控系统

---

## 预期效果

### 功能效果

#### 教师端

**备课效率提升:**
- 上传教学大纲后 **5分钟内** 完成诗词提取（传统方式需2-3小时）
- 单个教学材料生成时间 **30-60秒**（传统方式需30-60分钟）
- 10道练习题生成时间 **2-3分钟**（传统方式需1-2小时）
- 整体备课时间缩短 **70-80%**

**教学资源质量:**
- AI生成内容准确率 > 85%
- 支持人工编辑完善
- 多次生成选择最佳结果
- 标准化格式便于整理

**学情掌握:**
- 实时查看学生答题情况
- 多维度数据分析（按诗词、题型、时间）
- 自动生成学情报告
- 精准定位学生薄弱点

#### 学生端

**学习体验:**
- 在线答题流畅无卡顿
- 提交后 **即时获得批改结果**
- 错题自动收录，无需手工整理
- AI鼓励增强学习动力

**学习效率:**
- 错题本智能分类，复习效率提升 **50%**
- AI解析帮助理解错误原因
- 针对性练习，查漏补缺
- 成就系统激励持续学习


### 系统性能

**响应时间:**
- API平均响应时间: **< 200ms**
- 数据库查询时间: **< 50ms**
- WebSocket消息延迟: **< 100ms**
- 页面首屏加载: **< 2s**

**并发能力:**
- 支持 **1000+** 并发用户
- 支持 **100+** 并发AI任务
- 数据库连接池: 20-40连接
- Celery Worker: 可扩展到10+实例

**可用性:**
- 系统可用性: **99.5%+**
- 数据备份: 每日自动备份
- 故障恢复时间: **< 30分钟**
- 多服务商冗余，避免单点故障

### 成本效益

**开发成本:**
- 开发周期: **18-22周**（约4.5-5.5个月）
- 团队配置: 
  - 后端开发 2人
  - 前端开发 2人
  - 测试工程师 1人
  - 产品经理 1人
- 总人力成本: 约 **30-40万元**

**运营成本（月）:**
- 服务器: 2000-3000元（4核8G × 2台）
- 数据库: 1000-1500元（PostgreSQL云服务）
- AI API调用: 
  - 魔搭: 约0.01元/千tokens
  - 智谱: 约0.05元/千tokens
  - 预估月消耗: 1000-3000元（1000用户规模）
- CDN/OSS: 500-1000元
- **总计: 4500-8500元/月**

**收益预估:**
- 免费版: 基础功能，限制生成次数
- 标准版: 99元/月，不限生成次数
- 专业版: 299元/月，优先队列+高级功能
- 学校版: 9999元/年，支持500师生

假设1000付费用户（转化率10%）:
- 标准版800人 × 99元 = 79,200元
- 专业版200人 × 299元 = 59,800元
- **月收入: 约14万元**
- **年收入: 约168万元**

**投资回报:**
- 初期投资: 40万元（开发）+ 10万元（运营）= 50万元
- 年收入: 168万元
- 年利润: 168万 - 10万（运营成本）= 158万元
- **投资回报周期: 约4个月**

---

## 可能遇到的问题及解决方案

### 1. AI服务调用问题

#### 问题描述

**API密钥额度耗尽:**
- 用户配置的API密钥余额不足
- 突然无法生成内容
- 影响用户体验

**服务商接口限流:**
- 短时间内请求过多
- 返回429错误
- 任务失败率上升

**生成内容质量不稳定:**
- 同样的Prompt，不同时间生成结果差异大
- 有时生成无关内容
- 格式不符合预期

**不同服务商返回格式不一致:**
- 魔搭、智谱、OpenAI的API响应格式不同
- 需要分别处理
- 增加维护成本

#### 解决方案

**1. 多服务商自动切换机制**

```python
class AITaskScheduler:
    async def execute_with_fallback(self, user_id: UUID, function_type: str, 
                                    task_func: callable, *args, **kwargs):
        """执行AI任务，支持失败回退"""
        # 获取用户所有可用的API密钥
        api_keys = await self.get_available_keys(user_id, function_type)
        
        for api_key in api_keys:
            try:
                adapter = AIServiceFactory.create_adapter(
                    api_key.provider,
                    self.decrypt_key(api_key.encrypted_key)
                )
                
                result = await task_func(adapter, *args, **kwargs)
                
                # 记录成功调用
                await self.log_api_call(api_key.id, success=True)
                
                return result
                
            except QuotaExceededError:
                logger.warning(f"API key {api_key.id} quota exceeded")
                # 标记密钥额度不足
                await self.mark_key_quota_exceeded(api_key.id)
                continue
                
            except RateLimitError:
                logger.warning(f"API key {api_key.id} rate limited")
                # 等待后重试
                await asyncio.sleep(2)
                continue
                
            except Exception as e:
                logger.error(f"API call failed: {e}")
                await self.log_api_call(api_key.id, success=False, error=str(e))
                continue
        
        # 所有密钥都失败
        raise AIServiceError("所有AI服务商都不可用，请检查API密钥配置")
```

**2. 请求重试和指数退避策略**

```python
from tenacity import retry, stop_after_attempt, wait_exponential

class AIServiceAdapter:
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        reraise=True
    )
    async def generate_text_with_retry(self, prompt: str, **kwargs) -> str:
        """带重试的文本生成"""
        return await self.generate_text(prompt, **kwargs)
```

**3. Prompt模板库优化**

```python
class PromptTemplate:
    """Prompt模板管理"""
    
    TEMPLATES = {
        "poetry_appreciation": {
            "version": "v2.0",
            "prompt": """
你是一位资深的古诗文教师，请为以下古诗词撰写详细的鉴赏文章。

【诗词信息】
标题：{title}
作者：{author}（{dynasty}）
内容：
{content}

【鉴赏要求】
1. 整体意境和情感基调（200字）
2. 艺术价值和文学地位（200字）
3. 重点诗句赏析（300字）
4. 教学建议（100字）

【输出格式】
请使用Markdown格式，包含标题和小标题。
总字数控制在800-1000字。

【注意事项】
- 语言优美但不晦涩
- 适合{grade_level}学段学生理解
- 结合具体诗句分析
- 避免空洞的套话
""",
            "examples": [
                # Few-shot示例
                {
                    "input": {"title": "静夜思", "author": "李白"},
                    "output": "# 《静夜思》鉴赏\n\n## 整体意境..."
                }
            ]
        }
    }
    
    @classmethod
    def get_prompt(cls, template_name: str, **kwargs) -> str:
        """获取Prompt"""
        template = cls.TEMPLATES.get(template_name)
        if not template:
            raise ValueError(f"Template {template_name} not found")
        
        # 添加Few-shot示例
        examples_text = ""
        if template.get("examples"):
            examples_text = "\n【参考示例】\n"
            for ex in template["examples"]:
                examples_text += f"输入：{ex['input']}\n输出：{ex['output']}\n\n"
        
        return template["prompt"].format(**kwargs) + examples_text
```

**4. 本地缓存机制**

```python
class AICache:
    """AI生成结果缓存"""
    
    @staticmethod
    def get_cache_key(prompt: str, model: str) -> str:
        """生成缓存key"""
        import hashlib
        content = f"{prompt}:{model}"
        return f"ai_cache:{hashlib.md5(content.encode()).hexdigest()}"
    
    @staticmethod
    async def get_cached_result(prompt: str, model: str) -> Optional[str]:
        """获取缓存结果"""
        cache_key = AICache.get_cache_key(prompt, model)
        cached = await redis_client.get(cache_key)
        if cached:
            logger.info(f"Cache hit: {cache_key}")
            return cached.decode()
        return None
    
    @staticmethod
    async def cache_result(prompt: str, model: str, result: str, expire=86400):
        """缓存结果（默认24小时）"""
        cache_key = AICache.get_cache_key(prompt, model)
        await redis_client.setex(cache_key, expire, result)
```

**5. 内容质量检查**

```python
class ContentValidator:
    """生成内容质量验证"""
    
    @staticmethod
    def validate_teaching_material(content: str, material_type: str) -> bool:
        """验证教学材料质量"""
        # 检查长度
        if len(content) < 200:
            logger.warning("Content too short")
            return False
        
        # 检查是否包含关键词
        if material_type == "appreciation":
            required_keywords = ["意境", "情感", "艺术"]
            if not any(kw in content for kw in required_keywords):
                logger.warning("Missing required keywords")
                return False
        
        # 检查是否有明显错误
        error_patterns = [
            "抱歉",
            "无法生成",
            "我不能",
            "作为AI"
        ]
        if any(pattern in content for pattern in error_patterns):
            logger.warning("Content contains error patterns")
            return False
        
        return True
```

**预期效果:**
- AI调用成功率从85%提升到95%+
- 自动切换服务商，用户无感知
- 缓存命中率30%+，降低API调用成本
- 内容质量稳定性提升


### 2. 异步任务管理问题

#### 问题描述

**Celery Worker崩溃导致任务丢失:**
- Worker进程意外退出
- 正在执行的任务丢失
- 用户看到任务一直"执行中"

**长时间运行任务超时:**
- AI生成复杂内容时耗时过长
- 超过默认超时时间被强制终止
- 任务失败但没有明确提示

**任务状态同步延迟:**
- WebSocket推送延迟
- 用户看到的进度不准确
- 影响用户体验

**并发任务过多导致资源耗尽:**
- 多个用户同时生成大量内容
- 内存占用过高
- 系统响应变慢

#### 解决方案

**1. Celery任务持久化配置**

```python
# celery_config.py
celery_app.conf.update(
    # 任务持久化
    task_acks_late=True,  # 任务完成后才确认
    worker_prefetch_multiplier=1,  # 每次只取一个任务
    task_reject_on_worker_lost=True,  # Worker丢失时重新入队
    
    # 结果持久化
    result_backend='redis://localhost:6379/1',
    result_extended=True,
    result_expires=3600,  # 结果保留1小时
    
    # 任务路由
    task_routes={
        'tasks.generate_teaching_material': {'queue': 'ai_generation'},
        'tasks.generate_exercises': {'queue': 'ai_generation'},
        'tasks.grade_quiz': {'queue': 'grading'},
    },
    
    # 超时设置
    task_time_limit=600,  # 硬超时10分钟
    task_soft_time_limit=540,  # 软超时9分钟
)
```

**2. 任务状态管理**

```python
from enum import Enum

class TaskStatus(str, Enum):
    PENDING = "pending"
    STARTED = "started"
    PROGRESS = "progress"
    SUCCESS = "success"
    FAILURE = "failure"
    RETRY = "retry"

class TaskManager:
    """任务状态管理器"""
    
    @staticmethod
    async def create_task_record(task_id: str, user_id: UUID, task_type: str):
        """创建任务记录"""
        task = TaskRecord(
            id=task_id,
            user_id=user_id,
            task_type=task_type,
            status=TaskStatus.PENDING,
            created_at=datetime.utcnow()
        )
        db.add(task)
        await db.commit()
        return task
    
    @staticmethod
    async def update_task_status(task_id: str, status: TaskStatus, 
                                 progress: int = None, result: dict = None,
                                 error: str = None):
        """更新任务状态"""
        task = await db.get(TaskRecord, task_id)
        if task:
            task.status = status
            if progress is not None:
                task.progress = progress
            if result:
                task.result = result
            if error:
                task.error = error
            task.updated_at = datetime.utcnow()
            await db.commit()
            
            # 推送状态更新
            await WebSocketManager.send_to_user(task.user_id, {
                'type': 'task_update',
                'task_id': task_id,
                'status': status,
                'progress': progress,
                'result': result,
                'error': error
            })
```

**3. 任务超时处理**

```python
from celery.exceptions import SoftTimeLimitExceeded

@celery_app.task(bind=True)
def generate_teaching_material(self, user_id: str, poetry_id: str, material_type: str):
    """生成教学材料（带超时处理）"""
    try:
        # 更新状态
        TaskManager.update_task_status(self.request.id, TaskStatus.STARTED)
        
        # 执行任务
        result = perform_generation(user_id, poetry_id, material_type)
        
        # 成功
        TaskManager.update_task_status(
            self.request.id, 
            TaskStatus.SUCCESS, 
            progress=100,
            result=result
        )
        
        return result
        
    except SoftTimeLimitExceeded:
        # 软超时，尝试保存部分结果
        logger.warning(f"Task {self.request.id} soft timeout")
        TaskManager.update_task_status(
            self.request.id,
            TaskStatus.FAILURE,
            error="任务执行超时，请稍后重试"
        )
        raise
        
    except Exception as e:
        # 其他错误
        logger.error(f"Task {self.request.id} failed: {e}")
        TaskManager.update_task_status(
            self.request.id,
            TaskStatus.FAILURE,
            error=str(e)
        )
        
        # 自动重试（最多3次）
        if self.request.retries < 3:
            raise self.retry(exc=e, countdown=60)  # 1分钟后重试
        
        raise
```

**4. 并发控制**

```python
from redis import Redis
from contextlib import asynccontextmanager

class ConcurrencyLimiter:
    """并发限制器"""
    
    def __init__(self, redis_client: Redis):
        self.redis = redis_client
    
    @asynccontextmanager
    async def limit(self, user_id: str, max_concurrent: int = 3):
        """限制用户并发任务数"""
        key = f"user_tasks:{user_id}"
        
        # 获取当前任务数
        current = await self.redis.scard(key)
        
        if current >= max_concurrent:
            raise TooManyTasksError(f"最多同时执行{max_concurrent}个任务")
        
        # 添加任务
        task_id = str(uuid.uuid4())
        await self.redis.sadd(key, task_id)
        await self.redis.expire(key, 3600)  # 1小时过期
        
        try:
            yield task_id
        finally:
            # 移除任务
            await self.redis.srem(key, task_id)

# 使用示例
limiter = ConcurrencyLimiter(redis_client)

@app.post("/api/v1/teaching-materials/generate")
async def generate_material(request: GenerateMaterialRequest, user_id: UUID):
    async with limiter.limit(user_id, max_concurrent=3) as task_id:
        # 创建Celery任务
        task = generate_teaching_material.apply_async(
            args=[str(user_id), str(request.poetry_id), request.material_type],
            task_id=task_id
        )
        
        return {"task_id": task.id}
```

**5. 任务队列优先级**

```python
# 定义优先级队列
celery_app.conf.task_routes = {
    'tasks.generate_teaching_material': {
        'queue': 'ai_generation',
        'priority': 5  # 中等优先级
    },
    'tasks.grade_quiz': {
        'queue': 'grading',
        'priority': 10  # 高优先级（学生等待批改）
    },
    'tasks.generate_encouragement': {
        'queue': 'ai_generation',
        'priority': 8  # 较高优先级
    },
}

# 启动Worker时指定队列
# celery -A tasks.celery_app worker -Q grading,ai_generation --loglevel=info
```

**预期效果:**
- 任务丢失率 < 0.1%
- 任务超时自动重试，成功率提升到98%+
- 并发控制避免系统过载
- 高优先级任务（如批改）优先处理

### 3. 数据库性能问题

#### 问题描述

**学情查询涉及多表关联，速度慢:**
- 查询班级学生的所有答题记录
- 需要关联5-6张表
- 查询时间超过2秒

**诗词全文搜索效率低:**
- 使用LIKE查询诗词内容
- 数据量大时性能下降
- 用户体验差

**高并发写入导致锁竞争:**
- 多个学生同时提交答案
- 数据库锁等待
- 响应时间增加

#### 解决方案

**1. 数据库索引优化**

```sql
-- 用户相关索引
CREATE INDEX idx_user_username ON users(username);
CREATE INDEX idx_user_email ON users(email);
CREATE INDEX idx_user_role ON users(role);

-- 班级相关索引
CREATE INDEX idx_class_teacher ON classes(teacher_id);
CREATE INDEX idx_class_invite_code ON classes(invite_code);
CREATE INDEX idx_membership_class_student ON class_memberships(class_id, student_id);
CREATE INDEX idx_membership_status ON class_memberships(status);

-- 诗词相关索引
CREATE INDEX idx_poetry_user ON poetry(user_id);
CREATE INDEX idx_poetry_grade ON poetry(grade_level);
CREATE INDEX idx_poetry_title ON poetry(title);

-- 全文搜索索引
CREATE INDEX idx_poetry_content_fts ON poetry 
USING gin(to_tsvector('chinese', content));

-- 练习题相关索引
CREATE INDEX idx_exercise_poetry ON exercises(poetry_id);
CREATE INDEX idx_exercise_user ON exercises(user_id);

-- 测验相关索引
CREATE INDEX idx_quiz_user_created ON quizzes(user_id, created_at DESC);
CREATE INDEX idx_quiz_record_quiz ON quiz_records(quiz_id);
CREATE INDEX idx_quiz_record_user ON quiz_records(user_id);
CREATE INDEX idx_quiz_answer_record ON quiz_answers(quiz_record_id);

-- 错题本索引
CREATE INDEX idx_wrong_question_user_mastered ON wrong_questions(user_id, is_mastered);
CREATE INDEX idx_wrong_question_created ON wrong_questions(created_at DESC);

-- 复合索引
CREATE INDEX idx_api_key_user_provider_active 
ON api_keys(user_id, provider, function_type, is_active);
```

**2. 查询优化**

```python
from sqlalchemy import select
from sqlalchemy.orm import selectinload, joinedload

class StudentPerformanceQuery:
    """学生学情查询优化"""
    
    @staticmethod
    async def get_student_performance(class_id: UUID, student_id: UUID):
        """获取学生详细学情（优化版）"""
        
        # 使用selectinload预加载关联数据
        stmt = (
            select(User)
            .options(
                selectinload(User.quiz_records)
                .selectinload(QuizRecord.quiz)
                .selectinload(Quiz.poetry),
                
                selectinload(User.quiz_records)
                .selectinload(QuizRecord.answers)
                .selectinload(QuizAnswer.question),
                
                selectinload(User.wrong_questions)
                .selectinload(WrongQuestion.question)
            )
            .filter(User.id == student_id)
        )
        
        result = await db.execute(stmt)
        student = result.scalar_one()
        
        # 计算统计数据
        stats = {
            'total_quizzes': len(student.quiz_records),
            'avg_score': sum(r.score for r in student.quiz_records) / len(student.quiz_records) if student.quiz_records else 0,
            'wrong_question_count': len([wq for wq in student.wrong_questions if not wq.is_mastered])
        }
        
        return {
            'student': student,
            'stats': stats
        }
```

**3. 全文搜索优化**

```python
from sqlalchemy import func

class PoetrySearch:
    """诗词搜索优化"""
    
    @staticmethod
    async def search_poetry(keyword: str, filters: dict = None):
        """使用PostgreSQL全文搜索"""
        
        query = select(Poetry)
        
        if keyword:
            # 使用全文搜索
            ts_query = func.plainto_tsquery('chinese', keyword)
            ts_vector = func.to_tsvector('chinese', Poetry.content)
            
            query = query.filter(
                ts_vector.op('@@')(ts_query)
            ).order_by(
                func.ts_rank(ts_vector, ts_query).desc()
            )
        
        # 其他筛选条件
        if filters:
            if filters.get('grade_level'):
                query = query.filter(Poetry.grade_level == filters['grade_level'])
            if filters.get('author'):
                query = query.filter(Poetry.author.ilike(f"%{filters['author']}%"))
        
        result = await db.execute(query.limit(50))
        return result.scalars().all()
```

**4. Redis缓存层**

```python
import json
from typing import Optional

class CacheManager:
    """缓存管理器"""
    
    def __init__(self, redis_client):
        self.redis = redis_client
    
    async def get_or_set(self, key: str, fetch_func: callable, expire: int = 300):
        """获取缓存或执行查询"""
        # 尝试从缓存获取
        cached = await self.redis.get(key)
        if cached:
            return json.loads(cached)
        
        # 执行查询
        data = await fetch_func()
        
        # 存入缓存
        await self.redis.setex(key, expire, json.dumps(data, default=str))
        
        return data
    
    async def invalidate(self, pattern: str):
        """清除缓存"""
        keys = await self.redis.keys(pattern)
        if keys:
            await self.redis.delete(*keys)

# 使用示例
cache = CacheManager(redis_client)

async def get_class_students(class_id: UUID):
    """获取班级学生（带缓存）"""
    cache_key = f"class_students:{class_id}"
    
    async def fetch():
        result = await db.execute(
            select(User)
            .join(ClassMembership)
            .filter(
                ClassMembership.class_id == class_id,
                ClassMembership.status == 'approved'
            )
        )
        return [{'id': str(u.id), 'username': u.username} for u in result.scalars()]
    
    return await cache.get_or_set(cache_key, fetch, expire=600)
```

**5. 数据库连接池优化**

```python
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker

# 创建异步引擎
engine = create_async_engine(
    DATABASE_URL,
    echo=False,
    pool_size=20,  # 连接池大小
    max_overflow=40,  # 最大溢出连接数
    pool_pre_ping=True,  # 连接前检查
    pool_recycle=3600,  # 连接回收时间（1小时）
)

# 创建会话工厂
async_session = sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False
)

# 依赖注入
async def get_db():
    async with async_session() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()
```

**预期效果:**
- 学情查询时间从2秒降低到200ms
- 全文搜索响应时间 < 100ms
- 缓存命中率40%+
- 数据库连接利用率提升30%


### 4. WebSocket连接管理问题

#### 问题描述

**连接频繁断开重连:**
- 网络不稳定导致连接中断
- 用户频繁看到"连接中"提示
- 影响实时消息接收

**内存泄漏（连接未正确释放）:**
- 连接断开后未清理资源
- 内存占用持续增长
- 最终导致服务器崩溃

**消息丢失:**
- 连接断开时正在发送的消息丢失
- 用户错过重要通知
- 任务状态不同步

**跨服务器部署时连接无法共享:**
- 负载均衡后用户连接到不同服务器
- WebSocket连接无法跨服务器通信
- 消息推送失败

#### 解决方案

**1. 心跳机制**

```python
# 后端WebSocket管理
class ConnectionManager:
    def __init__(self):
        self.active_connections: Dict[str, Set[WebSocket]] = {}
        self.heartbeat_tasks: Dict[WebSocket, asyncio.Task] = {}
    
    async def connect(self, websocket: WebSocket, user_id: str):
        """建立连接"""
        await websocket.accept()
        
        if user_id not in self.active_connections:
            self.active_connections[user_id] = set()
        
        self.active_connections[user_id].add(websocket)
        
        # 启动心跳任务
        task = asyncio.create_task(self.heartbeat(websocket, user_id))
        self.heartbeat_tasks[websocket] = task
        
        logger.info(f"User {user_id} connected, total: {len(self.active_connections[user_id])}")
    
    async def heartbeat(self, websocket: WebSocket, user_id: str):
        """心跳检测"""
        try:
            while True:
                await asyncio.sleep(30)  # 每30秒发送心跳
                try:
                    await websocket.send_json({"type": "ping"})
                except Exception:
                    # 连接已断开
                    self.disconnect(websocket, user_id)
                    break
        except asyncio.CancelledError:
            pass
    
    def disconnect(self, websocket: WebSocket, user_id: str):
        """断开连接"""
        if user_id in self.active_connections:
            self.active_connections[user_id].discard(websocket)
            if not self.active_connections[user_id]:
                del self.active_connections[user_id]
        
        # 取消心跳任务
        if websocket in self.heartbeat_tasks:
            self.heartbeat_tasks[websocket].cancel()
            del self.heartbeat_tasks[websocket]
        
        logger.info(f"User {user_id} disconnected")

# 前端自动重连
class WebSocketClient {
  constructor(userId) {
    this.userId = userId
    this.ws = null
    this.reconnectAttempts = 0
    this.maxReconnectAttempts = 5
    this.reconnectDelay = 1000
  }
  
  connect() {
    this.ws = new WebSocket(`ws://localhost:8000/ws/${this.userId}`)
    
    this.ws.onopen = () => {
      console.log('WebSocket connected')
      this.reconnectAttempts = 0
      this.reconnectDelay = 1000
    }
    
    this.ws.onmessage = (event) => {
      const data = JSON.parse(event.data)
      if (data.type === 'ping') {
        // 响应心跳
        this.ws.send(JSON.stringify({ type: 'pong' }))
      } else {
        // 处理业务消息
        this.handleMessage(data)
      }
    }
    
    this.ws.onclose = () => {
      console.log('WebSocket disconnected')
      this.reconnect()
    }
    
    this.ws.onerror = (error) => {
      console.error('WebSocket error:', error)
    }
  }
  
  reconnect() {
    if (this.reconnectAttempts < this.maxReconnectAttempts) {
      this.reconnectAttempts++
      console.log(`Reconnecting... (${this.reconnectAttempts}/${this.maxReconnectAttempts})`)
      
      setTimeout(() => {
        this.connect()
      }, this.reconnectDelay)
      
      // 指数退避
      this.reconnectDelay *= 2
    } else {
      console.error('Max reconnect attempts reached')
      // 提示用户刷新页面
      ElMessage.error('连接已断开，请刷新页面')
    }
  }
}
```

**2. Redis Pub/Sub消息中间件**

```python
import asyncio
import json
from redis.asyncio import Redis

class MessageBroker:
    """消息代理（支持跨服务器）"""
    
    def __init__(self, redis_client: Redis):
        self.redis = redis_client
        self.pubsub = None
        self.subscribers = {}
    
    async def start(self):
        """启动订阅"""
        self.pubsub = self.redis.pubsub()
        await self.pubsub.psubscribe("task_updates:*")
        
        # 启动监听任务
        asyncio.create_task(self.listen())
    
    async def listen(self):
        """监听消息"""
        async for message in self.pubsub.listen():
            if message['type'] == 'pmessage':
                channel = message['channel'].decode()
                user_id = channel.split(':')[1]
                data = json.loads(message['data'])
                
                # 推送给本服务器的连接
                await self.notify_user(user_id, data)
    
    async def notify_user(self, user_id: str, message: dict):
        """通知用户"""
        if user_id in connection_manager.active_connections:
            await connection_manager.send_personal_message(message, user_id)
    
    async def publish(self, user_id: str, message: dict):
        """发布消息"""
        channel = f"task_updates:{user_id}"
        await self.redis.publish(channel, json.dumps(message))

# 在Celery任务中发布消息
message_broker = MessageBroker(redis_client)

@celery_app.task
def generate_material(user_id: str, poetry_id: str):
    try:
        # 执行任务
        result = do_generation()
        
        # 发布完成消息
        asyncio.run(message_broker.publish(user_id, {
            'type': 'task_complete',
            'task_id': self.request.id,
            'result': result
        }))
        
    except Exception as e:
        # 发布失败消息
        asyncio.run(message_broker.publish(user_id, {
            'type': 'task_failed',
            'task_id': self.request.id,
            'error': str(e)
        }))
```

**3. 消息持久化**

```python
class MessageQueue:
    """消息队列（防止消息丢失）"""
    
    @staticmethod
    async def enqueue_message(user_id: str, message: dict):
        """消息入队"""
        queue_key = f"message_queue:{user_id}"
        await redis_client.lpush(queue_key, json.dumps(message))
        await redis_client.expire(queue_key, 3600)  # 1小时过期
    
    @staticmethod
    async def dequeue_messages(user_id: str) -> list:
        """消息出队"""
        queue_key = f"message_queue:{user_id}"
        messages = []
        
        while True:
            data = await redis_client.rpop(queue_key)
            if not data:
                break
            messages.append(json.loads(data))
        
        return messages

# WebSocket连接建立时发送离线消息
@app.websocket("/ws/{user_id}")
async def websocket_endpoint(websocket: WebSocket, user_id: str):
    await connection_manager.connect(websocket, user_id)
    
    # 发送离线消息
    offline_messages = await MessageQueue.dequeue_messages(user_id)
    for msg in offline_messages:
        await websocket.send_json(msg)
    
    try:
        while True:
            data = await websocket.receive_text()
            # 处理客户端消息
    except WebSocketDisconnect:
        connection_manager.disconnect(websocket, user_id)
```

**4. 负载均衡配置**

```nginx
# Nginx配置WebSocket负载均衡
upstream websocket_backend {
    # 使用IP哈希保证同一用户连接到同一服务器
    ip_hash;
    
    server backend1:8000;
    server backend2:8000;
    server backend3:8000;
}

server {
    listen 443 ssl;
    server_name poetry-platform.com;
    
    location /ws {
        proxy_pass http://websocket_backend;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        
        # WebSocket超时设置
        proxy_read_timeout 3600s;
        proxy_send_timeout 3600s;
    }
}
```

**预期效果:**
- 连接稳定性提升，断线重连成功率99%+
- 内存泄漏问题解决，长期运行稳定
- 消息零丢失
- 支持多服务器部署

### 5. 安全性问题

#### 问题描述

**API密钥明文存储风险:**
- 数据库被攻击后密钥泄露
- 内部人员可查看密钥
- 合规性问题

**JWT令牌被窃取:**
- XSS攻击窃取localStorage中的token
- 令牌长期有效，风险高
- 无法主动撤销令牌

**SQL注入和XSS攻击:**
- 用户输入未充分验证
- 可能执行恶意代码
- 数据安全风险

**文件上传漏洞:**
- 上传恶意文件
- 文件名注入攻击
- 服务器被入侵

#### 解决方案

**1. API密钥加密存储**

```python
from cryptography.fernet import Fernet
import base64
import os

class APIKeyEncryption:
    """API密钥加密"""
    
    def __init__(self):
        # 从环境变量获取加密密钥
        key = os.getenv('ENCRYPTION_KEY')
        if not key:
            # 生成新密钥（仅开发环境）
            key = Fernet.generate_key()
            logger.warning(f"Generated new encryption key: {key.decode()}")
        else:
            key = key.encode()
        
        self.cipher = Fernet(key)
    
    def encrypt(self, api_key: str) -> str:
        """加密API密钥"""
        encrypted = self.cipher.encrypt(api_key.encode())
        return base64.b64encode(encrypted).decode()
    
    def decrypt(self, encrypted_key: str) -> str:
        """解密API密钥"""
        encrypted = base64.b64decode(encrypted_key.encode())
        decrypted = self.cipher.decrypt(encrypted)
        return decrypted.decode()
    
    @staticmethod
    def mask_key(api_key: str) -> str:
        """脱敏显示"""
        if len(api_key) > 10:
            return f"{api_key[:3]}***{api_key[-3:]}"
        return "***"

# 使用示例
encryption = APIKeyEncryption()

async def save_api_key(user_id: UUID, provider: str, api_key: str):
    """保存API密钥"""
    encrypted_key = encryption.encrypt(api_key)
    
    key_record = APIKey(
        user_id=user_id,
        provider=provider,
        encrypted_key=encrypted_key,
        masked_key=encryption.mask_key(api_key)
    )
    
    db.add(key_record)
    await db.commit()
```

**2. JWT安全增强**

```python
from datetime import datetime, timedelta
from jose import JWTError, jwt
import secrets

SECRET_KEY = os.getenv("SECRET_KEY")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30  # 短期token
REFRESH_TOKEN_EXPIRE_DAYS = 7  # 刷新token

class TokenManager:
    """Token管理"""
    
    @staticmethod
    def create_access_token(data: dict) -> str:
        """创建访问token"""
        to_encode = data.copy()
        expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
        to_encode.update({
            "exp": expire,
            "type": "access",
            "jti": secrets.token_urlsafe(16)  # JWT ID，用于撤销
        })
        return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    
    @staticmethod
    def create_refresh_token(data: dict) -> str:
        """创建刷新token"""
        to_encode = data.copy()
        expire = datetime.utcnow() + timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS)
        to_encode.update({
            "exp": expire,
            "type": "refresh",
            "jti": secrets.token_urlsafe(16)
        })
        return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    
    @staticmethod
    async def revoke_token(jti: str):
        """撤销token"""
        # 将token ID加入黑名单
        await redis_client.setex(
            f"revoked_token:{jti}",
            REFRESH_TOKEN_EXPIRE_DAYS * 86400,
            "1"
        )
    
    @staticmethod
    async def is_token_revoked(jti: str) -> bool:
        """检查token是否被撤销"""
        return await redis_client.exists(f"revoked_token:{jti}")

# 登录接口返回双token
@app.post("/api/v1/auth/login")
async def login(credentials: LoginRequest):
    user = await authenticate_user(credentials.username, credentials.password)
    
    access_token = TokenManager.create_access_token({"sub": str(user.id), "role": user.role})
    refresh_token = TokenManager.create_refresh_token({"sub": str(user.id)})
    
    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer"
    }

# 刷新token接口
@app.post("/api/v1/auth/refresh")
async def refresh_token(refresh_token: str):
    try:
        payload = jwt.decode(refresh_token, SECRET_KEY, algorithms=[ALGORITHM])
        
        # 检查token类型
        if payload.get("type") != "refresh":
            raise HTTPException(status_code=401, detail="Invalid token type")
        
        # 检查是否被撤销
        if await TokenManager.is_token_revoked(payload.get("jti")):
            raise HTTPException(status_code=401, detail="Token revoked")
        
        # 生成新的访问token
        access_token = TokenManager.create_access_token({
            "sub": payload.get("sub"),
            "role": payload.get("role")
        })
        
        return {"access_token": access_token}
        
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid token")
```

**3. 输入验证和防护**

```python
from pydantic import BaseModel, validator, Field
from typing import Optional
import re
import bleach

class PoetryCreate(BaseModel):
    """诗词创建请求验证"""
    title: str = Field(..., min_length=1, max_length=100)
    author: str = Field(..., min_length=1, max_length=50)
    dynasty: str = Field(..., min_length=1, max_length=20)
    content: str = Field(..., min_length=1, max_length=5000)
    grade_level: str
    textbook_version: Optional[str] = None
    
    @validator('title', 'author', 'content')
    def sanitize_html(cls, v):
        """清理HTML标签，防止XSS"""
        return bleach.clean(v, tags=[], strip=True)
    
    @validator('grade_level')
    def validate_grade_level(cls, v):
        """验证学段"""
        allowed = ['primary', 'middle', 'high']
        if v not in allowed:
            raise ValueError(f"grade_level must be one of {allowed}")
        return v
    
    @validator('content')
    def validate_content(cls, v):
        """验证内容格式"""
        # 检查是否包含恶意脚本
        dangerous_patterns = [
            r'<script',
            r'javascript:',
            r'onerror=',
            r'onclick='
        ]
        for pattern in dangerous_patterns:
            if re.search(pattern, v, re.IGNORECASE):
                raise ValueError("Content contains dangerous patterns")
        return v

# 使用SQLAlchemy ORM防止SQL注入
# 错误示例（SQL注入风险）
# query = f"SELECT * FROM users WHERE username = '{username}'"

# 正确示例（使用ORM）
user = await db.execute(
    select(User).filter(User.username == username)
)
```

**4. 文件上传安全**

```python
import os
import uuid
from pathlib import Path
from fastapi import UploadFile, HTTPException
import magic

class FileUploadValidator:
    """文件上传验证"""
    
    ALLOWED_EXTENSIONS = {'.docx', '.pdf', '.md', '.txt'}
    ALLOWED_MIME_TYPES = {
        'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
        'application/pdf',
        'text/markdown',
        'text/plain'
    }
    MAX_FILE_SIZE = 50 * 1024 * 1024  # 50MB
    
    @staticmethod
    async def validate_file(file: UploadFile) -> bool:
        """验证文件"""
        # 检查文件扩展名
        ext = Path(file.filename).suffix.lower()
        if ext not in FileUploadValidator.ALLOWED_EXTENSIONS:
            raise HTTPException(
                status_code=400,
                detail=f"File type not allowed. Allowed: {FileUploadValidator.ALLOWED_EXTENSIONS}"
            )
        
        # 读取文件内容
        content = await file.read()
        await file.seek(0)  # 重置文件指针
        
        # 检查文件大小
        if len(content) > FileUploadValidator.MAX_FILE_SIZE:
            raise HTTPException(
                status_code=400,
                detail=f"File too large. Max size: {FileUploadValidator.MAX_FILE_SIZE / 1024 / 1024}MB"
            )
        
        # 检查MIME类型（使用python-magic）
        mime_type = magic.from_buffer(content, mime=True)
        if mime_type not in FileUploadValidator.ALLOWED_MIME_TYPES:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid file type: {mime_type}"
            )
        
        return True
    
    @staticmethod
    def generate_safe_filename(original_filename: str) -> str:
        """生成安全的文件名"""
        ext = Path(original_filename).suffix.lower()
        # 使用UUID避免文件名冲突和路径遍历攻击
        safe_name = f"{uuid.uuid4()}{ext}"
        return safe_name

# 文件上传接口
@app.post("/api/v1/syllabus/upload")
async def upload_syllabus(
    file: UploadFile,
    current_user: User = Depends(get_current_user)
):
    # 验证文件
    await FileUploadValidator.validate_file(file)
    
    # 生成安全文件名
    safe_filename = FileUploadValidator.generate_safe_filename(file.filename)
    
    # 保存文件
    upload_dir = Path("uploads") / str(current_user.id)
    upload_dir.mkdir(parents=True, exist_ok=True)
    
    file_path = upload_dir / safe_filename
    
    with open(file_path, "wb") as f:
        content = await file.read()
        f.write(content)
    
    # 创建数据库记录
    syllabus = Syllabus(
        user_id=current_user.id,
        original_filename=file.filename,
        stored_filename=safe_filename,
        file_path=str(file_path)
    )
    db.add(syllabus)
    await db.commit()
    
    return {"syllabus_id": str(syllabus.id)}
```

**5. CORS和CSRF防护**

```python
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware

# CORS配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "https://poetry-platform.com",
        "https://www.poetry-platform.com"
    ],  # 生产环境只允许特定域名
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["*"],
    max_age=3600
)

# 可信主机
app.add_middleware(
    TrustedHostMiddleware,
    allowed_hosts=["poetry-platform.com", "*.poetry-platform.com"]
)

# CSRF Token
from fastapi import Header, HTTPException

async def verify_csrf_token(x_csrf_token: str = Header(None)):
    """验证CSRF Token"""
    if not x_csrf_token:
        raise HTTPException(status_code=403, detail="CSRF token missing")
    
    # 验证token（从session或Redis获取）
    stored_token = await redis_client.get(f"csrf_token:{x_csrf_token}")
    if not stored_token:
        raise HTTPException(status_code=403, detail="Invalid CSRF token")
    
    return x_csrf_token

# 需要CSRF保护的接口
@app.post("/api/v1/classes", dependencies=[Depends(verify_csrf_token)])
async def create_class(request: ClassCreate):
    pass
```

**预期效果:**
- API密钥加密存储，即使数据库泄露也无法直接使用
- JWT短期有效+刷新机制，降低被窃取风险
- 输入验证防止SQL注入和XSS攻击
- 文件上传安全，防止恶意文件
- 通过安全审计和渗透测试

---

## 总结

这个**诗词里的山河古诗文AI教辅备课平台**是一个创新性的教育科技项目，通过AI技术解决古诗文教学中的实际痛点。

### 核心优势

1. **多AI服务商集成** - 灵活、稳定、成本可控
2. **完整教学闭环** - 从备课到学情分析全覆盖
3. **智能化程度高** - 大纲解析、内容生成、智能批改
4. **用户体验优秀** - 实时反馈、自动化程度高
5. **技术架构先进** - 异步处理、微服务、容器化

### 实施建议

1. **采用敏捷开发** - 快速迭代，及时获取用户反馈
2. **MVP优先** - 先实现核心功能，验证市场需求
3. **重视测试** - 确保AI生成质量和系统稳定性
4. **关注安全** - 数据加密、权限控制、安全审计
5. **持续优化** - 根据用户反馈优化Prompt和功能

### 市场前景

- **目标用户**: 全国中小学古诗文教师（约100万+）
- **市场规模**: 教育信息化市场持续增长
- **竞争优势**: AI技术应用深度，多服务商支持
- **盈利模式**: SaaS订阅+学校版授权

这是一个技术难度适中、市场需求明确、商业前景良好的项目，值得投入开发。

---

**文档版本**: v1.0  
**最后更新**: 2024-01-15  
**作者**: 项目团队
