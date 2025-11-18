# AI服务调用重试与容错使用指南

本文档介绍如何使用AI服务调用的重试机制、熔断器和服务降级功能。

## 功能概述

### 1. 重试机制
- **指数退避重试**：失败后自动重试，等待时间呈指数增长
- **随机抖动**：避免多个请求同时重试造成的惊群效应
- **可配置参数**：最大重试次数、初始等待时间、最大等待时间等

### 2. 熔断器（Circuit Breaker）
- **自动熔断**：连续失败达到阈值后自动熔断，避免雪崩效应
- **半开状态**：熔断后经过恢复时间自动尝试恢复
- **手动重置**：支持手动重置熔断器状态

### 3. 服务降级
- **自动降级**：主服务失败后自动切换到备用服务
- **多级降级**：支持多个备用服务商的级联降级

### 4. 监控与日志
- **调用指标收集**：记录每次AI调用的成功率、耗时等指标
- **健康检查**：实时监控各服务商的健康状态
- **告警机制**：失败率超过阈值时自动告警

## 基本使用

### 1. 简单的重试调用

```python
from ai_scheduler import call_ai_service_with_retry
from ai_adapters import AIServiceFactory

# 创建适配器
adapter = AIServiceFactory.create_adapter("zhipu", "your_api_key")

# 带重试的调用
result = call_ai_service_with_retry(
    adapter,
    "generate_text",
    "请写一首关于春天的诗",
    max_retries=3  # 最多重试3次
)

print(result)
```

### 2. 自定义重试参数

```python
result = call_ai_service_with_retry(
    adapter,
    "generate_text",
    "请写一首关于春天的诗",
    max_retries=5,           # 最多重试5次
    initial_wait=2.0,        # 初始等待2秒
    max_wait=30.0,           # 最大等待30秒
    exponential_base=2.0,    # 指数基数为2
    jitter=True              # 启用随机抖动
)
```

### 3. 使用AITaskScheduler执行任务

```python
from ai_scheduler import AITaskScheduler
from database import get_db

# 创建调度器
db = next(get_db())
scheduler = AITaskScheduler(db)

# 执行任务（自动使用用户配置的激活密钥）
result = scheduler.execute_with_retry_strategy(
    user_id=user_id,
    function_type="text_generation",
    method_name="generate_text",
    "请写一首关于春天的诗",
    max_retries=3
)

print(f"结果: {result['result']}")
print(f"使用的服务商: {result['provider']}")
print(f"耗时: {result['duration']}秒")
print(f"尝试次数: {result['attempts']}")
```

### 4. 带服务降级的任务执行

```python
# 执行任务，失败后自动降级到备用服务商
result = scheduler.execute_with_fallback(
    user_id=user_id,
    function_type="text_generation",
    task_func=lambda adapter: adapter.generate_text("请写一首关于春天的诗"),
    fallback_providers=["modelscope", "openai"],  # 备用服务商列表
    max_retries=3
)

if result['fallback_used']:
    print(f"已降级到备用服务商: {result['provider']}")
```

### 5. 手动服务降级

```python
from ai_scheduler import call_ai_with_degradation

# 创建主适配器和备用适配器
primary_adapter = AIServiceFactory.create_adapter("zhipu", "key1")
fallback_adapters = [
    AIServiceFactory.create_adapter("modelscope", "key2"),
    AIServiceFactory.create_adapter("openai", "key3")
]

# 调用（自动降级）
result, provider = call_ai_with_degradation(
    primary_adapter,
    fallback_adapters,
    "generate_text",
    "请写一首关于春天的诗"
)

print(f"使用的服务商: {provider}")
print(f"结果: {result}")
```

## 熔断器使用

### 1. 获取熔断器状态

```python
from ai_scheduler import get_circuit_breaker, CircuitState

# 获取指定服务商的熔断器
breaker = get_circuit_breaker("zhipu")

print(f"状态: {breaker.state}")
print(f"失败次数: {breaker.failure_count}")
print(f"最后失败时间: {breaker.last_failure_time}")
```

### 2. 手动重置熔断器

```python
from ai_scheduler import reset_circuit_breaker, reset_all_circuit_breakers

# 重置单个服务商的熔断器
success = reset_circuit_breaker("zhipu")
if success:
    print("熔断器已重置")

# 重置所有熔断器
reset_all_circuit_breakers()
```

### 3. 通过熔断器调用函数

```python
from ai_scheduler import get_circuit_breaker

breaker = get_circuit_breaker("zhipu")

def risky_operation():
    # 可能失败的操作
    return adapter.generate_text("test")

try:
    result = breaker.call(risky_operation)
    print(f"成功: {result}")
except Exception as e:
    print(f"失败: {e}")
```

## 监控与健康检查

### 1. 获取服务健康状态

```python
from ai_scheduler import get_ai_service_health

health = get_ai_service_health()

print(f"时间戳: {health['timestamp']}")
print(f"整体指标: {health['overall_metrics']}")

for provider, status in health['providers'].items():
    print(f"\n服务商: {provider}")
    print(f"  状态: {status['state']}")
    print(f"  是否健康: {status['is_healthy']}")
    print(f"  失败次数: {status['failure_count']}")
```

### 2. 获取调用指标

```python
from ai_scheduler import ai_metrics

# 获取整体统计
stats = ai_metrics.get_statistics()
print(f"总调用次数: {stats['total_calls']}")
print(f"成功次数: {stats['successful_calls']}")
print(f"失败次数: {stats['failed_calls']}")
print(f"成功率: {stats['success_rate']}")
print(f"平均耗时: {stats['average_duration']}")
```

### 3. 获取特定服务商的统计

```python
from ai_scheduler import get_provider_statistics

stats = get_provider_statistics("zhipu")
print(f"服务商: {stats['provider']}")
print(f"总调用: {stats['total_calls']}")
print(f"成功率: {stats['success_rate']}")
print(f"平均耗时: {stats['average_duration']}")
print(f"最近调用: {stats['recent_calls']}")
```

### 4. 使用监控器

```python
from ai_scheduler import AIServiceMonitor

# 创建监控器（失败率超过50%时告警）
monitor = AIServiceMonitor(alert_threshold=0.5)

# 检查健康状态
health_check = monitor.check_health()

if not health_check['is_healthy']:
    print("警告：AI服务不健康！")
    for alert in health_check['alerts']:
        print(f"  [{alert['level']}] {alert['message']}")

# 获取最近的告警
recent_alerts = monitor.get_recent_alerts(limit=10)
for alert in recent_alerts:
    print(f"{alert['timestamp']}: {alert['message']}")
```

## 日志记录

### 1. 记录AI调用摘要

```python
from ai_scheduler import log_ai_call_summary
from uuid import uuid4

log_ai_call_summary(
    user_id=uuid4(),
    function_type="text_generation",
    provider="zhipu",
    success=True,
    duration=2.5,
    metadata={
        "prompt_length": 100,
        "response_length": 500
    }
)
```

### 2. 查看日志

所有AI调用都会自动记录日志，包括：
- 调用开始和结束
- 重试尝试
- 失败原因
- 熔断器状态变化
- 服务降级事件

日志级别：
- `INFO`: 正常调用和成功
- `WARNING`: 重试和降级
- `ERROR`: 失败和熔断

## 最佳实践

### 1. 合理设置重试次数

```python
# 对于关键任务，增加重试次数
result = call_ai_service_with_retry(
    adapter,
    "generate_text",
    prompt,
    max_retries=5  # 关键任务
)

# 对于非关键任务，减少重试次数
result = call_ai_service_with_retry(
    adapter,
    "generate_text",
    prompt,
    max_retries=2  # 非关键任务
)
```

### 2. 配置多个备用服务商

```python
# 为每个功能类型配置多个服务商
# 主服务商：智谱（性能最好）
# 备用1：魔搭（成本较低）
# 备用2：OpenAI（质量最高）

result = scheduler.execute_with_fallback(
    user_id=user_id,
    function_type="text_generation",
    task_func=task_func,
    fallback_providers=["modelscope", "openai"]
)
```

### 3. 定期检查服务健康状态

```python
import schedule
import time

def check_ai_health():
    health = get_ai_service_health()
    
    for provider, status in health['providers'].items():
        if not status['is_healthy']:
            print(f"警告：{provider} 服务不健康")
            # 发送告警通知
            send_alert(f"{provider} service is unhealthy")

# 每5分钟检查一次
schedule.every(5).minutes.do(check_ai_health)

while True:
    schedule.run_pending()
    time.sleep(1)
```

### 4. 在Celery任务中使用

```python
from celery import Task
from ai_scheduler import AITaskScheduler

class AITask(Task):
    def run(self, user_id, prompt):
        db = get_db()
        scheduler = AITaskScheduler(db)
        
        try:
            result = scheduler.execute_with_fallback(
                user_id=user_id,
                function_type="text_generation",
                task_func=lambda adapter: adapter.generate_text(prompt),
                fallback_providers=["modelscope", "openai"],
                max_retries=3
            )
            
            return {
                "status": "success",
                "result": result['result'],
                "provider": result['provider']
            }
        except Exception as e:
            return {
                "status": "failed",
                "error": str(e)
            }
```

## 错误处理

### 1. 捕获特定错误

```python
from ai_adapters import AIServiceException

try:
    result = call_ai_service_with_retry(adapter, "generate_text", prompt)
except AIServiceException as e:
    if e.error_code == "CIRCUIT_BREAKER_OPEN":
        print("服务熔断中，请稍后重试")
    elif e.error_code == "MAX_RETRIES_EXCEEDED":
        print("重试次数已用尽")
    elif e.error_code == "ALL_PROVIDERS_FAILED":
        print("所有服务商都不可用")
    else:
        print(f"AI服务错误: {e.message}")
```

### 2. 优雅降级

```python
def generate_with_fallback(prompt):
    try:
        # 尝试使用AI生成
        result = scheduler.execute_with_retry_strategy(
            user_id=user_id,
            function_type="text_generation",
            method_name="generate_text",
            prompt,
            max_retries=3
        )
        return result['result']
    except Exception as e:
        # AI失败，返回默认内容
        logger.error(f"AI generation failed: {e}")
        return "抱歉，AI服务暂时不可用，请稍后重试。"
```

## 性能优化建议

1. **合理设置超时时间**：避免长时间等待
2. **使用连接池**：复用HTTP连接
3. **批量处理**：将多个请求合并为一个批次
4. **缓存结果**：对相同的请求使用缓存
5. **异步处理**：使用Celery处理耗时任务

## 故障排查

### 问题1：熔断器频繁打开

**原因**：服务商API不稳定或配额不足

**解决方案**：
```python
# 1. 检查服务商状态
health = get_ai_service_health()
print(health['providers']['zhipu'])

# 2. 增加失败阈值
breaker = CircuitBreaker(
    failure_threshold=10,  # 增加到10次
    recovery_timeout=120   # 增加恢复时间到2分钟
)

# 3. 切换到备用服务商
```

### 问题2：重试次数过多导致响应慢

**原因**：重试次数设置过高

**解决方案**：
```python
# 减少重试次数
result = call_ai_service_with_retry(
    adapter,
    "generate_text",
    prompt,
    max_retries=2,  # 减少到2次
    initial_wait=0.5  # 减少初始等待时间
)
```

### 问题3：所有服务商都失败

**原因**：网络问题或所有服务商都不可用

**解决方案**：
```python
# 1. 检查网络连接
# 2. 验证API密钥是否有效
# 3. 检查服务商状态页面
# 4. 使用本地缓存或默认响应
```

## API参考

详细的API文档请参考：
- `ai_scheduler.py` - 调度器和重试机制
- `ai_adapters.py` - AI服务适配器
- `test_ai_retry_fault_tolerance.py` - 测试用例和示例

## 更新日志

### v1.0.0 (2024-01-10)
- 实现基础重试机制
- 添加熔断器功能
- 支持服务降级
- 添加监控和日志功能
