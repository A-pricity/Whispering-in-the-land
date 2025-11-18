"""
AI服务调用重试与容错功能测试
测试重试机制、熔断器、服务降级等功能
"""
import pytest
import time
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime, timedelta
from uuid import uuid4

from ai_scheduler import (
    CircuitBreaker,
    CircuitState,
    AICallMetrics,
    call_ai_service_with_retry,
    call_ai_with_degradation,
    get_circuit_breaker,
    reset_circuit_breaker,
    get_ai_service_health,
    AIServiceMonitor,
    ai_metrics,
    circuit_breakers
)
from ai_adapters import AIServiceAdapter, AIServiceException


class MockAdapter(AIServiceAdapter):
    """测试用的模拟适配器"""
    
    def __init__(self, api_key: str, should_fail: bool = False, fail_count: int = 0):
        super().__init__(api_key)
        self.should_fail = should_fail
        self.fail_count = fail_count
        self.call_count = 0
    
    def generate_text(self, prompt: str, **kwargs) -> str:
        self.call_count += 1
        
        if self.should_fail:
            raise AIServiceException(
                message="Mock service error",
                provider="mock",
                error_code="MOCK_ERROR"
            )
        
        if self.call_count <= self.fail_count:
            raise AIServiceException(
                message=f"Mock failure {self.call_count}",
                provider="mock",
                error_code="MOCK_ERROR"
            )
        
        return f"Generated text for: {prompt}"
    
    def generate_image(self, prompt: str, **kwargs) -> str:
        return "http://example.com/image.jpg"
    
    def validate_api_key(self) -> bool:
        return True
    
    def get_provider_name(self) -> str:
        return "mock"


class TestCircuitBreaker:
    """熔断器测试"""
    
    def test_circuit_breaker_closed_state(self):
        """测试熔断器关闭状态（正常工作）"""
        breaker = CircuitBreaker(failure_threshold=3, recovery_timeout=60)
        
        def success_func():
            return "success"
        
        result = breaker.call(success_func)
        
        assert result == "success"
        assert breaker.state == CircuitState.CLOSED
        assert breaker.failure_count == 0
    
    def test_circuit_breaker_opens_after_threshold(self):
        """测试熔断器在达到失败阈值后打开"""
        breaker = CircuitBreaker(failure_threshold=3, recovery_timeout=60)
        
        def failing_func():
            raise Exception("Test error")
        
        # 触发3次失败
        for i in range(3):
            with pytest.raises(Exception):
                breaker.call(failing_func)
        
        assert breaker.state == CircuitState.OPEN
        assert breaker.failure_count == 3
        
        # 熔断器打开后，应该立即拒绝调用
        with pytest.raises(AIServiceException) as exc_info:
            breaker.call(failing_func)
        
        assert exc_info.value.error_code == "CIRCUIT_BREAKER_OPEN"
    
    def test_circuit_breaker_half_open_recovery(self):
        """测试熔断器半开状态和恢复"""
        breaker = CircuitBreaker(failure_threshold=2, recovery_timeout=1)
        
        def failing_func():
            raise Exception("Test error")
        
        # 触发失败，打开熔断器
        for i in range(2):
            with pytest.raises(Exception):
                breaker.call(failing_func)
        
        assert breaker.state == CircuitState.OPEN
        
        # 等待恢复超时
        time.sleep(1.1)
        
        # 下次调用应该进入半开状态
        def success_func():
            return "recovered"
        
        result = breaker.call(success_func)
        
        assert result == "recovered"
        assert breaker.state == CircuitState.CLOSED
        assert breaker.failure_count == 0
    
    def test_circuit_breaker_reset(self):
        """测试手动重置熔断器"""
        breaker = CircuitBreaker(failure_threshold=2)
        
        def failing_func():
            raise Exception("Test error")
        
        # 触发失败
        for i in range(2):
            with pytest.raises(Exception):
                breaker.call(failing_func)
        
        assert breaker.state == CircuitState.OPEN
        
        # 手动重置
        breaker.reset()
        
        assert breaker.state == CircuitState.CLOSED
        assert breaker.failure_count == 0


class TestAICallMetrics:
    """AI调用指标测试"""
    
    def test_record_successful_call(self):
        """测试记录成功调用"""
        metrics = AICallMetrics()
        
        metrics.record_call(
            provider="test_provider",
            function_type="text_generation",
            duration=1.5,
            success=True
        )
        
        assert metrics.total_calls == 1
        assert metrics.successful_calls == 1
        assert metrics.failed_calls == 0
        assert metrics.total_duration == 1.5
    
    def test_record_failed_call(self):
        """测试记录失败调用"""
        metrics = AICallMetrics()
        
        metrics.record_call(
            provider="test_provider",
            function_type="text_generation",
            duration=0.5,
            success=False,
            error="Test error"
        )
        
        assert metrics.total_calls == 1
        assert metrics.successful_calls == 0
        assert metrics.failed_calls == 1
    
    def test_get_statistics(self):
        """测试获取统计信息"""
        metrics = AICallMetrics()
        
        # 记录多次调用
        metrics.record_call("provider1", "text_gen", 1.0, True)
        metrics.record_call("provider1", "text_gen", 2.0, True)
        metrics.record_call("provider1", "text_gen", 1.5, False, "Error")
        
        stats = metrics.get_statistics()
        
        assert stats["total_calls"] == 3
        assert stats["successful_calls"] == 2
        assert stats["failed_calls"] == 1
        assert "66.67%" in stats["success_rate"]
        assert "1.50s" in stats["average_duration"]


class TestRetryMechanism:
    """重试机制测试"""
    
    def test_retry_success_on_first_attempt(self):
        """测试第一次尝试就成功"""
        adapter = MockAdapter("test_key", should_fail=False)
        
        result = call_ai_service_with_retry(
            adapter,
            "generate_text",
            "test prompt",
            max_retries=3
        )
        
        assert result == "Generated text for: test prompt"
        assert adapter.call_count == 1
    
    def test_retry_success_after_failures(self):
        """测试重试后成功"""
        # 前2次失败，第3次成功
        adapter = MockAdapter("test_key", fail_count=2)
        
        result = call_ai_service_with_retry(
            adapter,
            "generate_text",
            "test prompt",
            max_retries=3
        )
        
        assert result == "Generated text for: test prompt"
        assert adapter.call_count == 3
    
    def test_retry_exhausted(self):
        """测试重试次数用尽"""
        adapter = MockAdapter("test_key", should_fail=True)
        
        with pytest.raises(AIServiceException) as exc_info:
            call_ai_service_with_retry(
                adapter,
                "generate_text",
                "test prompt",
                max_retries=3
            )
        
        assert exc_info.value.error_code == "MAX_RETRIES_EXCEEDED"
        assert adapter.call_count == 3
    
    def test_retry_with_exponential_backoff(self):
        """测试指数退避重试"""
        # 重置熔断器状态
        circuit_breakers.clear()
        
        adapter = MockAdapter("test_key", fail_count=2)
        
        start_time = time.time()
        result = call_ai_service_with_retry(
            adapter,
            "generate_text",
            "test prompt",
            max_retries=3,
            initial_wait=0.1,
            exponential_base=2.0
        )
        duration = time.time() - start_time
        
        # 应该等待了至少 0.1 + 0.2 = 0.3秒（但由于抖动可能稍短）
        # 验证至少有一些等待时间（大于0.15秒）
        assert duration >= 0.15
        assert result == "Generated text for: test prompt"
        # 验证确实进行了3次调用（2次失败 + 1次成功）
        assert adapter.call_count == 3


class TestServiceDegradation:
    """服务降级测试"""
    
    def test_degradation_to_fallback(self):
        """测试降级到备用服务"""
        # 重置熔断器状态
        circuit_breakers.clear()
        
        primary_adapter = MockAdapter("primary_key", should_fail=True)
        fallback_adapter = MockAdapter("fallback_key", should_fail=False)
        
        result, provider = call_ai_with_degradation(
            primary_adapter,
            [fallback_adapter],
            "generate_text",
            "test prompt"
        )
        
        assert result == "Generated text for: test prompt"
        assert provider == "mock"
        assert primary_adapter.call_count >= 1
        assert fallback_adapter.call_count >= 1
    
    def test_degradation_all_fail(self):
        """测试所有服务都失败"""
        primary_adapter = MockAdapter("primary_key", should_fail=True)
        fallback1 = MockAdapter("fallback1_key", should_fail=True)
        fallback2 = MockAdapter("fallback2_key", should_fail=True)
        
        with pytest.raises(AIServiceException) as exc_info:
            call_ai_with_degradation(
                primary_adapter,
                [fallback1, fallback2],
                "generate_text",
                "test prompt"
            )
        
        assert exc_info.value.error_code == "ALL_PROVIDERS_FAILED"


class TestHealthMonitoring:
    """健康监控测试"""
    
    def test_get_service_health(self):
        """测试获取服务健康状态"""
        # 清理之前的状态
        circuit_breakers.clear()
        
        # 创建一些熔断器
        breaker1 = get_circuit_breaker("provider1")
        breaker2 = get_circuit_breaker("provider2")
        
        health = get_ai_service_health()
        
        assert "timestamp" in health
        assert "providers" in health
        assert "overall_metrics" in health
        assert "provider1" in health["providers"]
        assert "provider2" in health["providers"]
    
    def test_reset_circuit_breaker(self):
        """测试重置熔断器"""
        circuit_breakers.clear()
        
        breaker = get_circuit_breaker("test_provider")
        breaker.failure_count = 5
        breaker.state = CircuitState.OPEN
        
        success = reset_circuit_breaker("test_provider")
        
        assert success is True
        assert breaker.state == CircuitState.CLOSED
        assert breaker.failure_count == 0
    
    def test_ai_service_monitor(self):
        """测试AI服务监控器"""
        monitor = AIServiceMonitor(alert_threshold=0.5)
        
        # 模拟一些失败的调用
        ai_metrics.total_calls = 10
        ai_metrics.successful_calls = 3
        ai_metrics.failed_calls = 7
        
        health_check = monitor.check_health()
        
        assert "health" in health_check
        assert "alerts" in health_check
        assert "is_healthy" in health_check
        
        # 应该有告警（成功率低于50%）
        assert len(health_check["alerts"]) > 0


class TestIntegration:
    """集成测试"""
    
    def test_full_retry_with_circuit_breaker(self):
        """测试重试机制与熔断器的集成"""
        circuit_breakers.clear()
        
        adapter = MockAdapter("test_key", fail_count=1)
        
        # 第一次调用：第1次失败，第2次成功
        result = call_ai_service_with_retry(
            adapter,
            "generate_text",
            "test prompt",
            max_retries=3
        )
        
        assert result == "Generated text for: test prompt"
        
        breaker = get_circuit_breaker("mock")
        assert breaker.state == CircuitState.CLOSED
        assert breaker.failure_count == 0
    
    def test_metrics_collection_during_retry(self):
        """测试重试过程中的指标收集"""
        # 重置指标
        ai_metrics.total_calls = 0
        ai_metrics.successful_calls = 0
        ai_metrics.failed_calls = 0
        ai_metrics.call_history.clear()
        
        adapter = MockAdapter("test_key", fail_count=2)
        
        result = call_ai_service_with_retry(
            adapter,
            "generate_text",
            "test prompt",
            max_retries=3
        )
        
        # 应该记录了1次成功调用（最终成功）
        assert ai_metrics.successful_calls >= 1
        assert len(ai_metrics.call_history) >= 1


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
