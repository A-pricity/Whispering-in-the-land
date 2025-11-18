# AI服务适配器架构使用指南

## 概述

AI服务适配器架构提供了统一的接口来集成多个AI服务提供商（魔搭、智谱、OpenAI等），支持灵活的服务商切换和智能任务调度。

## 核心组件

### 1. AIServiceAdapter（抽象基类）

所有AI服务适配器的基类，定义了统一的接口：

```python
from ai_adapters import AIServiceAdapter

class AIServiceAdapter(ABC):
    def generate_text(self, prompt: str, **kwargs) -> str:
        """文本生成"""
        pass
    
    def generate_image(self, prompt: str, **kwargs) -> str:
        """图像生成"""
        pass
    
    def validate_api_key(self) -> bool:
        """验证API密钥"""
        pass
```

### 2. 具体适配器实现

#### ModelScopeAdapter（魔搭）
```python
from ai_adapters import ModelScopeAdapter

adapter = ModelScopeAdapter(api_key="your_modelscope_key")
text = adapter.generate_text("写一首关于春天的诗")
```

#### ZhipuAdapter（智谱）
```python
from ai_adapters import ZhipuAdapter

adapter = ZhipuAdapter(api_key="your_zhipu_key")
text = adapter.generate_text("写一首关于春天的诗")
```

#### OpenAIAdapter（OpenAI）
```python
from ai_adapters import OpenAIAdapter

adapter = OpenAIAdapter(api_key="your_openai_key")
text = adapter.generate_text("写一首关于春天的诗")
```

### 3. AIServiceFactory（工厂类）

用于创建和管理适配器实例：

```python
from ai_adapters import AIServiceFactory

# 创建适配器
adapter = AIServiceFactory.create_adapter("modelscope", "your_api_key")

# 注册自定义适配器
class CustomAdapter(AIServiceAdapter):
    # 实现抽象方法
    pass

AIServiceFactory.register_adapter("custom", CustomAdapter)

# 获取支持的服务商列表
providers = AIServiceFactory.get_supported_providers()
# ['modelscope', 'zhipu', 'openai']
```

### 4. AITaskScheduler（任务调度器）

智能调度器，根据用户配置自动选择合适的AI服务：

```python
from ai_scheduler import AITaskScheduler
from database import get_db

db = get_db()
scheduler = AITaskScheduler(db)

# 获取用户激活的适配器
adapter = scheduler.get_active_adapter(
    user_id=user_id,
    function_type="text_generation"
)

# 执行AI任务
result = adapter.generate_text("写一首诗")

# 带失败回退的执行
def my_task(adapter):
    return adapter.generate_text("写一首诗")

result = scheduler.execute_with_fallback(
    user_id=user_id,
    function_type="text_generation",
    task_func=my_task,
    fallback_providers=["zhipu", "openai"]  # 备用服务商
)
```

## 使用场景

### 场景1：在Celery任务中使用

```python
from celery import Task
from ai_scheduler import AITaskScheduler
from database import SessionLocal

@celery_app.task(bind=True)
def generate_teaching_material(self, user_id: str, poetry_id: str):
    db = SessionLocal()
    try:
        # 创建调度器
        scheduler = AITaskScheduler(db)
        
        # 获取适配器
        adapter = scheduler.get_active_adapter(user_id, "text_generation")
        
        # 构建提示词
        prompt = f"为诗词{poetry_id}生成教学材料..."
        
        # 调用AI生成
        content = adapter.generate_text(prompt)
        
        # 保存结果
        save_material(content)
        
        return {"status": "success"}
    finally:
        db.close()
```

### 场景2：在API端点中使用

```python
from fastapi import APIRouter, Depends
from ai_scheduler import AITaskScheduler
from database import get_db
from auth import get_current_user

router = APIRouter()

@router.post("/generate-material")
async def generate_material(
    poetry_id: str,
    material_type: str,
    current_user = Depends(get_current_user),
    db = Depends(get_db)
):
    # 验证用户配置
    scheduler = AITaskScheduler(db)
    validation = scheduler.validate_user_configuration(
        current_user.id,
        ["text_generation"]
    )
    
    if not validation["is_valid"]:
        return {
            "error": "请先配置AI服务密钥",
            "missing": validation["missing_functions"]
        }
    
    # 创建异步任务
    task = generate_teaching_material.delay(
        str(current_user.id),
        poetry_id
    )
    
    return {"task_id": task.id}
```

### 场景3：带重试机制的调用

```python
from ai_scheduler import call_ai_service_with_retry

# 自动重试最多3次
result = call_ai_service_with_retry(
    adapter,
    "generate_text",
    "写一首诗",
    max_retries=3,
    temperature=0.7,
    max_tokens=2000
)
```

## 添加新的AI服务商

### 步骤1：创建适配器类

```python
from ai_adapters import AIServiceAdapter, AIServiceException
import logging

logger = logging.getLogger(__name__)

class NewProviderAdapter(AIServiceAdapter):
    """新服务商适配器"""
    
    def __init__(self, api_key: str):
        super().__init__(api_key)
        # 初始化SDK客户端
        from new_provider_sdk import Client
        self.client = Client(api_key)
    
    def generate_text(self, prompt: str, **kwargs) -> str:
        try:
            response = self.client.generate(
                prompt=prompt,
                model=kwargs.get('model', 'default-model'),
                temperature=kwargs.get('temperature', 0.7)
            )
            return response.text
        except Exception as e:
            logger.error(f"Text generation failed: {e}")
            raise AIServiceException(
                message=str(e),
                provider="new_provider",
                error_code="AI_SERVICE_ERROR"
            )
    
    def generate_image(self, prompt: str, **kwargs) -> str:
        try:
            response = self.client.generate_image(
                prompt=prompt,
                size=kwargs.get('size', '512x512')
            )
            return response.url
        except Exception as e:
            logger.error(f"Image generation failed: {e}")
            raise AIServiceException(
                message=str(e),
                provider="new_provider",
                error_code="AI_SERVICE_ERROR"
            )
    
    def validate_api_key(self) -> bool:
        try:
            return self.client.validate()
        except:
            return False
```

### 步骤2：注册适配器

```python
from ai_adapters import AIServiceFactory

AIServiceFactory.register_adapter("new_provider", NewProviderAdapter)
```

### 步骤3：更新数据模型

在 `models.py` 中添加新的服务商枚举：

```python
class ServiceProvider(str, enum.Enum):
    MODELSCOPE = "modelscope"
    ZHIPU = "zhipu"
    OPENAI = "openai"
    NEW_PROVIDER = "new_provider"  # 添加新服务商
```

## 错误处理

所有适配器方法在失败时都会抛出 `AIServiceException`：

```python
from ai_adapters import AIServiceException

try:
    result = adapter.generate_text("prompt")
except AIServiceException as e:
    print(f"Provider: {e.provider}")
    print(f"Error: {e.message}")
    print(f"Code: {e.error_code}")
```

## 最佳实践

1. **使用调度器而非直接创建适配器**
   ```python
   # 推荐
   scheduler = AITaskScheduler(db)
   adapter = scheduler.get_active_adapter(user_id, "text_generation")
   
   # 不推荐
   adapter = ModelScopeAdapter(api_key)
   ```

2. **验证用户配置**
   ```python
   validation = scheduler.validate_user_configuration(
       user_id,
       ["text_generation", "image_generation"]
   )
   if not validation["is_valid"]:
       # 提示用户配置缺失的功能
       pass
   ```

3. **使用重试机制**
   ```python
   result = call_ai_service_with_retry(
       adapter,
       "generate_text",
       prompt,
       max_retries=3
   )
   ```

4. **实现失败回退**
   ```python
   result = scheduler.execute_with_fallback(
       user_id,
       "text_generation",
       task_func,
       fallback_providers=["zhipu", "openai"]
   )
   ```

## 配置说明

用户需要在个人中心配置API密钥：

1. 添加API密钥（会自动加密存储）
2. 为每个功能类型激活一个密钥
3. 系统会自动使用激活的密钥

功能类型：
- `text_generation`: 文本生成（教学材料、练习题等）
- `image_generation`: 图像生成（鼓励师配图等）

## 注意事项

1. **API密钥安全**：所有密钥都会加密存储，不会明文保存
2. **SDK依赖**：实际使用前需要安装对应服务商的SDK
3. **错误处理**：所有AI调用都应该包含错误处理逻辑
4. **成本控制**：建议实现调用次数限制和成本监控

## 测试

运行单元测试：

```bash
pytest backend/test_ai_adapters.py -v
```

测试覆盖：
- 适配器创建和初始化
- 工厂模式和注册机制
- 任务调度器功能
- 重试机制
- 错误处理

## 未来扩展

当前架构支持以下扩展：

1. **添加更多服务商**：通过注册机制轻松添加
2. **负载均衡**：可以实现多个密钥的负载均衡
3. **成本优化**：根据成本自动选择服务商
4. **性能监控**：记录每次调用的耗时和Token消耗
5. **智能路由**：根据任务类型自动选择最优服务商
