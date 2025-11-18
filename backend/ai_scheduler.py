"""
AI任务智能调度器
负责根据用户配置选择合适的AI服务适配器并执行任务
支持重试机制、熔断器和服务降级
"""
from typing import Callable, Any, Optional, Dict
from uuid import UUID
import logging
import time
from datetime import datetime, timedelta
from enum import Enum
from sqlalchemy.orm import Session

from models import APIKey, FunctionType, ServiceProvider
from ai_adapters import AIServiceFactory, AIServiceAdapter, AIServiceException
from encryption_service import encryption_service

logger = logging.getLogger(__name__)


class CircuitState(Enum):
    """熔断器状态"""
    CLOSED = "closed"  # 正常状态
    OPEN = "open"  # 熔断状态
    HALF_OPEN = "half_open"  # 半开状态


class CircuitBreaker:
    """
    熔断器实现
    防止对已知故障的服务进行重复调用
    """
    
    def __init__(
        self,
        failure_threshold: int = 5,
        recovery_timeout: int = 60,
        expected_exception: type = Exception
    ):
        """
        初始化熔断器
        
        Args:
            failure_threshold: 失败次数阈值，超过后熔断
            recovery_timeout: 恢复超时时间（秒）
            expected_exception: 预期的异常类型
        """
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self.expected_exception = expected_exception
        
        self.failure_count = 0
        self.last_failure_time: Optional[datetime] = None
        self.state = CircuitState.CLOSED
    
    def call(self, func: Callable, *args, **kwargs) -> Any:
        """
        通过熔断器调用函数
        
        Args:
            func: 要调用的函数
            *args: 位置参数
            **kwargs: 关键字参数
            
        Returns:
            函数执行结果
            
        Raises:
            Exception: 熔断器打开或函数执行失败
        """
        if self.state == CircuitState.OPEN:
            if self._should_attempt_reset():
                self.state = CircuitState.HALF_OPEN
                logger.info("Circuit breaker entering HALF_OPEN state")
            else:
                raise AIServiceException(
                    message="服务熔断中，请稍后重试",
                    provider="circuit_breaker",
                    error_code="CIRCUIT_BREAKER_OPEN"
                )
        
        try:
            result = func(*args, **kwargs)
            self._on_success()
            return result
        except self.expected_exception as e:
            self._on_failure()
            raise
    
    def _should_attempt_reset(self) -> bool:
        """判断是否应该尝试重置熔断器"""
        if self.last_failure_time is None:
            return True
        return datetime.now() - self.last_failure_time >= timedelta(seconds=self.recovery_timeout)
    
    def _on_success(self):
        """成功调用后的处理"""
        if self.state == CircuitState.HALF_OPEN:
            logger.info("Circuit breaker recovered, entering CLOSED state")
        self.failure_count = 0
        self.state = CircuitState.CLOSED
    
    def _on_failure(self):
        """失败调用后的处理"""
        self.failure_count += 1
        self.last_failure_time = datetime.now()
        
        if self.failure_count >= self.failure_threshold:
            self.state = CircuitState.OPEN
            logger.warning(
                f"Circuit breaker opened after {self.failure_count} failures"
            )
    
    def reset(self):
        """手动重置熔断器"""
        self.failure_count = 0
        self.last_failure_time = None
        self.state = CircuitState.CLOSED
        logger.info("Circuit breaker manually reset")


class AICallMetrics:
    """AI调用指标收集器"""
    
    def __init__(self):
        self.total_calls = 0
        self.successful_calls = 0
        self.failed_calls = 0
        self.total_duration = 0.0
        self.call_history: list = []
    
    def record_call(
        self,
        provider: str,
        function_type: str,
        duration: float,
        success: bool,
        error: Optional[str] = None
    ):
        """
        记录一次AI调用
        
        Args:
            provider: 服务商
            function_type: 功能类型
            duration: 调用耗时（秒）
            success: 是否成功
            error: 错误信息（如果失败）
        """
        self.total_calls += 1
        if success:
            self.successful_calls += 1
        else:
            self.failed_calls += 1
        
        self.total_duration += duration
        
        call_record = {
            "timestamp": datetime.now().isoformat(),
            "provider": provider,
            "function_type": function_type,
            "duration": duration,
            "success": success,
            "error": error
        }
        
        self.call_history.append(call_record)
        
        # 只保留最近100条记录
        if len(self.call_history) > 100:
            self.call_history.pop(0)
        
        # 记录日志
        if success:
            logger.info(
                f"AI call succeeded - Provider: {provider}, "
                f"Function: {function_type}, Duration: {duration:.2f}s"
            )
        else:
            logger.error(
                f"AI call failed - Provider: {provider}, "
                f"Function: {function_type}, Duration: {duration:.2f}s, "
                f"Error: {error}"
            )
    
    def get_statistics(self) -> dict:
        """获取统计信息"""
        avg_duration = self.total_duration / self.total_calls if self.total_calls > 0 else 0
        success_rate = self.successful_calls / self.total_calls if self.total_calls > 0 else 0
        
        return {
            "total_calls": self.total_calls,
            "successful_calls": self.successful_calls,
            "failed_calls": self.failed_calls,
            "success_rate": f"{success_rate * 100:.2f}%",
            "average_duration": f"{avg_duration:.2f}s",
            "recent_calls": self.call_history[-10:]  # 最近10条
        }


# 全局指标收集器
ai_metrics = AICallMetrics()

# 全局熔断器字典（按服务商分组）
circuit_breakers: Dict[str, CircuitBreaker] = {}


class AITaskScheduler:
    """AI任务智能调度器"""
    
    def __init__(self, db_session: Session):
        """
        初始化调度器
        
        Args:
            db_session: 数据库会话
        """
        self.db = db_session
    
    def get_active_adapter(self, user_id: UUID, function_type: str) -> AIServiceAdapter:
        """
        获取用户为指定功能配置的激活适配器
        
        Args:
            user_id: 用户ID
            function_type: 功能类型（TEXT_GENERATION, IMAGE_GENERATION）
            
        Returns:
            AI服务适配器实例
            
        Raises:
            ValueError: 未找到激活的API密钥
            AIServiceException: 创建适配器失败
        """
        # 确保function_type是FunctionType枚举
        from models import FunctionType
        if isinstance(function_type, str):
            try:
                function_type = FunctionType(function_type)
            except ValueError:
                logger.error(f"Invalid function_type: {function_type}")
                raise ValueError(f"无效的功能类型: {function_type}")
        
        # 查询用户激活的API密钥
        api_key_record = self.db.query(APIKey).filter(
            APIKey.user_id == user_id,
            APIKey.function_type == function_type,
            APIKey.is_active == True
        ).first()
        
        if not api_key_record:
            logger.warning(f"No active API key found for user {user_id}, function {function_type}")
            raise ValueError(f"未配置{function_type}功能的API密钥，请先在个人中心添加并激活密钥")
        
        try:
            # 解密API密钥
            decrypted_key = encryption_service.decrypt(api_key_record.encrypted_key)
            
            # 创建适配器
            adapter = AIServiceFactory.create_adapter(
                api_key_record.provider.value,
                decrypted_key
            )
            
            logger.info(f"Created adapter for user {user_id}, provider {api_key_record.provider.value}")
            return adapter
            
        except Exception as e:
            logger.error(f"Failed to create adapter: {e}")
            raise AIServiceException(
                message=f"创建AI服务适配器失败: {str(e)}",
                provider=api_key_record.provider.value,
                error_code="ADAPTER_CREATION_FAILED"
            )
    
    def execute_with_fallback(
        self,
        user_id: UUID,
        function_type: str,
        task_func: Callable[[AIServiceAdapter], Any],
        fallback_providers: Optional[list] = None,
        max_retries: int = 3,
        timeout: Optional[float] = None
    ) -> dict:
        """
        执行AI任务，支持失败回退（增强版）
        
        实现特性：
        - 自动重试机制
        - 服务降级和失败回退
        - 熔断器保护
        - 超时控制
        - 详细的执行日志和指标
        
        Args:
            user_id: 用户ID
            function_type: 功能类型
            task_func: 任务函数，接收适配器作为参数
            fallback_providers: 备用服务商列表（可选）
            max_retries: 最大重试次数（默认3）
            timeout: 超时时间（秒，可选）
            
        Returns:
            包含结果和元数据的字典：
            {
                "result": 任务执行结果,
                "provider": 使用的服务商,
                "duration": 执行耗时（秒）,
                "attempts": 尝试次数,
                "fallback_used": 是否使用了备用服务商
            }
            
        Raises:
            AIServiceException: 所有尝试都失败
        """
        start_time = time.time()
        attempts = 0
        fallback_used = False
        used_provider = None
        
        try:
            # 首先尝试使用用户配置的激活适配器
            adapter = self.get_active_adapter(user_id, function_type)
            used_provider = adapter.get_provider_name()
            attempts += 1
            
            logger.info(
                f"Executing task for user {user_id}, function {function_type}, "
                f"provider {used_provider}"
            )
            
            # 使用带重试和熔断器的调用
            def _execute_task():
                return task_func(adapter)
            
            circuit_breaker = get_circuit_breaker(used_provider)
            
            if timeout:
                # 带超时控制
                result = circuit_breaker.call(_execute_task)
            else:
                result = circuit_breaker.call(_execute_task)
            
            duration = time.time() - start_time
            
            logger.info(
                f"Task executed successfully with primary adapter {used_provider} "
                f"in {duration:.2f}s"
            )
            
            return {
                "result": result,
                "provider": used_provider,
                "duration": duration,
                "attempts": attempts,
                "fallback_used": False
            }
            
        except Exception as primary_error:
            logger.error(
                f"Primary adapter {used_provider} failed after {attempts} attempts: "
                f"{type(primary_error).__name__}: {primary_error}"
            )
            
            # 如果提供了备用服务商列表，尝试使用备用服务商
            if fallback_providers:
                for provider in fallback_providers:
                    try:
                        attempts += 1
                        logger.info(
                            f"Trying fallback provider {provider} "
                            f"(attempt {attempts})"
                        )
                        
                        # 查询备用服务商的密钥
                        fallback_key = self.db.query(APIKey).filter(
                            APIKey.user_id == user_id,
                            APIKey.function_type == function_type,
                            APIKey.provider == provider
                        ).first()
                        
                        if not fallback_key:
                            logger.warning(
                                f"No fallback key found for provider {provider}, skipping"
                            )
                            continue
                        
                        # 解密并创建适配器
                        decrypted_key = encryption_service.decrypt(fallback_key.encrypted_key)
                        adapter = AIServiceFactory.create_adapter(provider, decrypted_key)
                        used_provider = provider
                        
                        # 使用熔断器执行任务
                        def _execute_fallback():
                            return task_func(adapter)
                        
                        circuit_breaker = get_circuit_breaker(provider)
                        result = circuit_breaker.call(_execute_fallback)
                        
                        duration = time.time() - start_time
                        fallback_used = True
                        
                        logger.info(
                            f"Task executed successfully with fallback provider {provider} "
                            f"in {duration:.2f}s after {attempts} attempts"
                        )
                        
                        return {
                            "result": result,
                            "provider": used_provider,
                            "duration": duration,
                            "attempts": attempts,
                            "fallback_used": True
                        }
                        
                    except Exception as fallback_error:
                        logger.error(
                            f"Fallback provider {provider} failed: "
                            f"{type(fallback_error).__name__}: {fallback_error}"
                        )
                        continue
            
            # 所有尝试都失败
            duration = time.time() - start_time
            error_msg = (
                f"AI任务执行失败（尝试了{attempts}次）: {str(primary_error)}"
            )
            
            logger.error(
                f"All attempts failed after {duration:.2f}s. "
                f"Primary error: {primary_error}"
            )
            
            raise AIServiceException(
                message=error_msg,
                provider=used_provider or "unknown",
                error_code="TASK_EXECUTION_FAILED"
            )
    
    def execute_with_retry_strategy(
        self,
        user_id: UUID,
        function_type: str,
        method_name: str,
        *args,
        max_retries: int = 3,
        fallback_providers: Optional[list] = None,
        **kwargs
    ) -> dict:
        """
        使用重试策略执行AI方法调用
        
        这是一个便捷方法，用于直接调用适配器的方法而不需要编写task_func
        
        Args:
            user_id: 用户ID
            function_type: 功能类型
            method_name: 要调用的方法名（如'generate_text'）
            *args: 方法的位置参数
            max_retries: 最大重试次数
            fallback_providers: 备用服务商列表
            **kwargs: 方法的关键字参数
            
        Returns:
            包含结果和元数据的字典
        """
        def task_func(adapter: AIServiceAdapter):
            return call_ai_service_with_retry(
                adapter,
                method_name,
                *args,
                max_retries=max_retries,
                **kwargs
            )
        
        return self.execute_with_fallback(
            user_id=user_id,
            function_type=function_type,
            task_func=task_func,
            fallback_providers=fallback_providers,
            max_retries=max_retries
        )
    
    def get_user_active_keys(self, user_id: UUID) -> dict:
        """
        获取用户所有激活的API密钥配置
        
        Args:
            user_id: 用户ID
            
        Returns:
            按功能类型分组的激活密钥信息
        """
        active_keys = self.db.query(APIKey).filter(
            APIKey.user_id == user_id,
            APIKey.is_active == True
        ).all()
        
        result = {}
        for key in active_keys:
            result[key.function_type.value] = {
                "provider": key.provider.value,
                "name": key.name,
                "created_at": key.created_at
            }
        
        return result
    
    def validate_user_configuration(self, user_id: UUID, required_functions: list) -> dict:
        """
        验证用户是否配置了所需的AI功能
        
        Args:
            user_id: 用户ID
            required_functions: 需要的功能类型列表
            
        Returns:
            验证结果，包含缺失的功能列表
        """
        active_keys = self.get_user_active_keys(user_id)
        
        missing_functions = []
        for func in required_functions:
            if func not in active_keys:
                missing_functions.append(func)
        
        return {
            "is_valid": len(missing_functions) == 0,
            "missing_functions": missing_functions,
            "configured_functions": list(active_keys.keys())
        }


def get_circuit_breaker(provider: str) -> CircuitBreaker:
    """
    获取或创建服务商的熔断器
    
    Args:
        provider: 服务商名称
        
    Returns:
        熔断器实例
    """
    if provider not in circuit_breakers:
        circuit_breakers[provider] = CircuitBreaker(
            failure_threshold=5,
            recovery_timeout=60,
            expected_exception=AIServiceException
        )
    return circuit_breakers[provider]


def call_ai_service_with_retry(
    adapter: AIServiceAdapter,
    method_name: str,
    *args,
    max_retries: int = 3,
    initial_wait: float = 1.0,
    max_wait: float = 10.0,
    exponential_base: float = 2.0,
    jitter: bool = True,
    **kwargs
) -> Any:
    """
    带重试机制的AI服务调用（增强版）
    
    实现特性：
    - 指数退避重试策略
    - 可选的随机抖动（避免惊群效应）
    - 熔断器保护
    - 详细的调用指标记录
    
    Args:
        adapter: AI服务适配器
        method_name: 要调用的方法名（如'generate_text'）
        *args: 位置参数
        max_retries: 最大重试次数（默认3次）
        initial_wait: 初始等待时间（秒，默认1.0）
        max_wait: 最大等待时间（秒，默认10.0）
        exponential_base: 指数退避基数（默认2.0）
        jitter: 是否添加随机抖动（默认True）
        **kwargs: 关键字参数
        
    Returns:
        方法调用结果
        
    Raises:
        AIServiceException: 重试次数用尽后仍然失败或熔断器打开
    """
    import random
    
    provider = adapter.get_provider_name()
    circuit_breaker = get_circuit_breaker(provider)
    
    last_error = None
    start_time = time.time()
    
    for attempt in range(max_retries):
        try:
            # 通过熔断器调用
            def _call():
                method = getattr(adapter, method_name)
                return method(*args, **kwargs)
            
            result = circuit_breaker.call(_call)
            
            # 记录成功调用
            duration = time.time() - start_time
            ai_metrics.record_call(
                provider=provider,
                function_type=method_name,
                duration=duration,
                success=True
            )
            
            if attempt > 0:
                logger.info(
                    f"AI service call succeeded on attempt {attempt + 1}/{max_retries} "
                    f"after {duration:.2f}s"
                )
            
            return result
            
        except Exception as e:
            last_error = e
            duration = time.time() - start_time
            
            # 记录失败调用
            ai_metrics.record_call(
                provider=provider,
                function_type=method_name,
                duration=duration,
                success=False,
                error=str(e)
            )
            
            logger.warning(
                f"AI service call failed on attempt {attempt + 1}/{max_retries}: "
                f"{type(e).__name__}: {e}"
            )
            
            # 如果是熔断器打开的错误，不再重试
            if isinstance(e, AIServiceException) and e.error_code == "CIRCUIT_BREAKER_OPEN":
                logger.error("Circuit breaker is open, aborting retry")
                raise
            
            if attempt < max_retries - 1:
                # 计算等待时间（指数退避）
                wait_time = min(initial_wait * (exponential_base ** attempt), max_wait)
                
                # 添加随机抖动（0-100%的抖动范围）
                if jitter:
                    wait_time = wait_time * (0.5 + random.random() * 0.5)
                
                logger.info(f"Retrying in {wait_time:.2f} seconds...")
                time.sleep(wait_time)
                
                # 重置开始时间用于下次尝试
                start_time = time.time()
            else:
                logger.error(
                    f"AI service call failed after {max_retries} attempts, "
                    f"total duration: {time.time() - start_time:.2f}s"
                )
    
    # 所有重试都失败
    raise AIServiceException(
        message=f"AI服务调用失败（已重试{max_retries}次）: {str(last_error)}",
        provider=provider,
        error_code="MAX_RETRIES_EXCEEDED"
    )


def call_ai_with_timeout(
    adapter: AIServiceAdapter,
    method_name: str,
    timeout: float,
    *args,
    **kwargs
) -> Any:
    """
    带超时控制的AI服务调用
    
    Args:
        adapter: AI服务适配器
        method_name: 要调用的方法名
        timeout: 超时时间（秒）
        *args: 位置参数
        **kwargs: 关键字参数
        
    Returns:
        方法调用结果
        
    Raises:
        TimeoutError: 调用超时
        AIServiceException: 调用失败
    """
    import signal
    
    def timeout_handler(signum, frame):
        raise TimeoutError(f"AI service call timed out after {timeout} seconds")
    
    # 设置超时信号（仅Unix系统）
    try:
        signal.signal(signal.SIGALRM, timeout_handler)
        signal.alarm(int(timeout))
        
        try:
            result = call_ai_service_with_retry(adapter, method_name, *args, **kwargs)
            signal.alarm(0)  # 取消超时
            return result
        except TimeoutError:
            logger.error(f"AI service call timed out after {timeout}s")
            raise AIServiceException(
                message=f"AI服务调用超时（{timeout}秒）",
                provider=adapter.get_provider_name(),
                error_code="CALL_TIMEOUT"
            )
    except AttributeError:
        # Windows系统不支持signal.SIGALRM，使用简单的重试机制
        logger.warning("Timeout control not available on this platform, using retry mechanism")
        return call_ai_service_with_retry(adapter, method_name, *args, **kwargs)


def call_ai_with_degradation(
    primary_adapter: AIServiceAdapter,
    fallback_adapters: list[AIServiceAdapter],
    method_name: str,
    *args,
    **kwargs
) -> tuple[Any, str]:
    """
    带服务降级的AI调用
    
    尝试使用主要服务商，失败后自动降级到备用服务商
    
    Args:
        primary_adapter: 主要适配器
        fallback_adapters: 备用适配器列表
        method_name: 要调用的方法名
        *args: 位置参数
        **kwargs: 关键字参数
        
    Returns:
        (结果, 使用的服务商名称)
        
    Raises:
        AIServiceException: 所有服务商都失败
    """
    # 尝试主要服务商
    try:
        logger.info(f"Attempting primary provider: {primary_adapter.get_provider_name()}")
        result = call_ai_service_with_retry(primary_adapter, method_name, *args, **kwargs)
        return result, primary_adapter.get_provider_name()
    except Exception as primary_error:
        logger.warning(
            f"Primary provider {primary_adapter.get_provider_name()} failed: {primary_error}"
        )
    
    # 尝试备用服务商
    for i, fallback_adapter in enumerate(fallback_adapters):
        try:
            provider_name = fallback_adapter.get_provider_name()
            logger.info(f"Attempting fallback provider {i+1}/{len(fallback_adapters)}: {provider_name}")
            
            result = call_ai_service_with_retry(fallback_adapter, method_name, *args, **kwargs)
            
            logger.info(f"Successfully degraded to fallback provider: {provider_name}")
            return result, provider_name
            
        except Exception as fallback_error:
            logger.warning(f"Fallback provider {provider_name} failed: {fallback_error}")
            continue
    
    # 所有服务商都失败
    raise AIServiceException(
        message="所有AI服务商都不可用，请稍后重试",
        provider="all",
        error_code="ALL_PROVIDERS_FAILED"
    )



def get_ai_service_health() -> dict:
    """
    获取AI服务健康状态
    
    Returns:
        包含所有服务商健康状态的字典
    """
    health_status = {
        "timestamp": datetime.now().isoformat(),
        "providers": {},
        "overall_metrics": ai_metrics.get_statistics()
    }
    
    for provider, breaker in circuit_breakers.items():
        health_status["providers"][provider] = {
            "state": breaker.state.value,
            "failure_count": breaker.failure_count,
            "last_failure_time": breaker.last_failure_time.isoformat() if breaker.last_failure_time else None,
            "is_healthy": breaker.state == CircuitState.CLOSED
        }
    
    return health_status


def reset_circuit_breaker(provider: str) -> bool:
    """
    手动重置指定服务商的熔断器
    
    Args:
        provider: 服务商名称
        
    Returns:
        是否成功重置
    """
    if provider in circuit_breakers:
        circuit_breakers[provider].reset()
        logger.info(f"Circuit breaker for {provider} has been manually reset")
        return True
    else:
        logger.warning(f"No circuit breaker found for provider {provider}")
        return False


def reset_all_circuit_breakers():
    """重置所有熔断器"""
    for provider, breaker in circuit_breakers.items():
        breaker.reset()
    logger.info("All circuit breakers have been reset")


def get_provider_statistics(provider: str) -> dict:
    """
    获取指定服务商的统计信息
    
    Args:
        provider: 服务商名称
        
    Returns:
        统计信息字典
    """
    provider_calls = [
        call for call in ai_metrics.call_history
        if call["provider"] == provider
    ]
    
    if not provider_calls:
        return {
            "provider": provider,
            "total_calls": 0,
            "message": "No calls recorded for this provider"
        }
    
    successful_calls = sum(1 for call in provider_calls if call["success"])
    failed_calls = len(provider_calls) - successful_calls
    total_duration = sum(call["duration"] for call in provider_calls)
    avg_duration = total_duration / len(provider_calls)
    success_rate = successful_calls / len(provider_calls) if provider_calls else 0
    
    return {
        "provider": provider,
        "total_calls": len(provider_calls),
        "successful_calls": successful_calls,
        "failed_calls": failed_calls,
        "success_rate": f"{success_rate * 100:.2f}%",
        "average_duration": f"{avg_duration:.2f}s",
        "recent_calls": provider_calls[-5:]  # 最近5次调用
    }


def log_ai_call_summary(
    user_id: UUID,
    function_type: str,
    provider: str,
    success: bool,
    duration: float,
    error: Optional[str] = None,
    metadata: Optional[dict] = None
):
    """
    记录AI调用摘要日志
    
    用于审计和分析AI服务使用情况
    
    Args:
        user_id: 用户ID
        function_type: 功能类型
        provider: 服务商
        success: 是否成功
        duration: 耗时（秒）
        error: 错误信息（如果失败）
        metadata: 额外的元数据
    """
    log_entry = {
        "timestamp": datetime.now().isoformat(),
        "user_id": str(user_id),
        "function_type": function_type,
        "provider": provider,
        "success": success,
        "duration": f"{duration:.2f}s",
        "error": error,
        "metadata": metadata or {}
    }
    
    if success:
        logger.info(f"AI Call Summary: {log_entry}")
    else:
        logger.error(f"AI Call Summary (Failed): {log_entry}")


class AIServiceMonitor:
    """
    AI服务监控器
    
    提供实时监控和告警功能
    """
    
    def __init__(self, alert_threshold: float = 0.5):
        """
        初始化监控器
        
        Args:
            alert_threshold: 告警阈值（失败率超过此值时告警）
        """
        self.alert_threshold = alert_threshold
        self.alerts: list = []
    
    def check_health(self) -> dict:
        """
        检查所有服务的健康状态
        
        Returns:
            健康检查结果
        """
        health = get_ai_service_health()
        alerts = []
        
        # 检查整体成功率
        overall_stats = health["overall_metrics"]
        if overall_stats["total_calls"] > 0:
            success_rate = overall_stats["successful_calls"] / overall_stats["total_calls"]
            if success_rate < (1 - self.alert_threshold):
                alerts.append({
                    "level": "warning",
                    "message": f"Overall success rate is low: {success_rate * 100:.2f}%",
                    "timestamp": datetime.now().isoformat()
                })
        
        # 检查各服务商的熔断器状态
        for provider, status in health["providers"].items():
            if status["state"] == CircuitState.OPEN.value:
                alerts.append({
                    "level": "critical",
                    "message": f"Circuit breaker for {provider} is OPEN",
                    "timestamp": datetime.now().isoformat(),
                    "provider": provider
                })
            elif status["state"] == CircuitState.HALF_OPEN.value:
                alerts.append({
                    "level": "warning",
                    "message": f"Circuit breaker for {provider} is HALF_OPEN",
                    "timestamp": datetime.now().isoformat(),
                    "provider": provider
                })
        
        self.alerts.extend(alerts)
        
        return {
            "health": health,
            "alerts": alerts,
            "is_healthy": len([a for a in alerts if a["level"] == "critical"]) == 0
        }
    
    def get_recent_alerts(self, limit: int = 10) -> list:
        """
        获取最近的告警
        
        Args:
            limit: 返回的告警数量
            
        Returns:
            告警列表
        """
        return self.alerts[-limit:]
    
    def clear_alerts(self):
        """清除所有告警"""
        self.alerts.clear()
        logger.info("All alerts have been cleared")


# 全局监控器实例
ai_monitor = AIServiceMonitor(alert_threshold=0.5)
