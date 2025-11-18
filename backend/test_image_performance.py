"""
图像生成功能性能测试

测试内容：
1. 并发生成测试
2. 负载测试
3. 响应时间测试
4. 缓存性能测试
5. 数据库查询性能测试
"""
import asyncio
import aiohttp
import time
import statistics
import json
import logging
from typing import List, Dict, Any, Tuple
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
import uuid
import random
import sys
import os

# 添加backend目录到路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class ImageGenerationPerformanceTest:

    """图像生成性能测试类"""
    
    def __init__(self, base_url: str = "http://localhost:8000"):
        self.base_url = base_url
        self.test_results = {}
    
    # ========== 并发生成测试 ==========
    
    async def test_concurrent_generation(
        self,
        num_concurrent: int = 10,
        total_requests: int = 50
    ) -> Dict[str, Any]:
        """
        测试并发图像生成
        
        Args:
            num_concurrent: 并发数
            total_requests: 总请求数
            
        Returns:
            测试结果
        """
        logger.info(f"Starting concurrent generation test: {num_concurrent} concurrent, {total_requests} total")
        
        start_time = time.time()
        response_times = []
        success_count = 0
        error_count = 0
        errors = []
        
        async with aiohttp.ClientSession() as session:
            # 创建测试任务
            tasks = []
            for i in range(total_requests):
                task = self._generate_image_request(session, i)
                tasks.append(task)
            
            # 限制并发数执行
            semaphore = asyncio.Semaphore(num_concurrent)
            
            async def bounded_task(task):
                async with semaphore:
                    return await task
            
            # 执行所有任务
            results = await asyncio.gather(
                *[bounded_task(task) for task in tasks],
                return_exceptions=True
            )
            
            # 统计结果
            for result in results:
                if isinstance(result, Exception):
                    error_count += 1
                    errors.append(str(result))
                elif result:
                    success_count += 1
                    response_times.append(result['response_time'])
        
        end_time = time.time()
        total_time = end_time - start_time
        
        # 计算统计数据
        test_result = {
            'test_name': 'concurrent_generation',
            'num_concurrent': num_concurrent,
            'total_requests': total_requests,
            'success_count': success_count,
            'error_count': error_count,
            'success_rate': (success_count / total_requests * 100) if total_requests > 0 else 0,
            'total_time': total_time,
            'requests_per_second': total_requests / total_time if total_time > 0 else 0,
            'avg_response_time': statistics.mean(response_times) if response_times else 0,
            'min_response_time': min(response_times) if response_times else 0,
            'max_response_time': max(response_times) if response_times else 0,
            'median_response_time': statistics.median(response_times) if response_times else 0,
            'p95_response_time': self._percentile(response_times, 95) if response_times else 0,
            'p99_response_time': self._percentile(response_times, 99) if response_times else 0,
            'errors': errors[:10]  # 只保留前10个错误
        }
        
        logger.info(f"Concurrent test completed: {success_count}/{total_requests} successful")
        logger.info(f"Average response time: {test_result['avg_response_time']:.2f}s")
        logger.info(f"Requests per second: {test_result['requests_per_second']:.2f}")
        
        self.test_results['concurrent_generation'] = test_result
        return test_result
    
    async def _generate_image_request(
        self,
        session: aiohttp.ClientSession,
        request_id: int
    ) -> Dict[str, Any]:
        """发送图像生成请求"""
        
        # 模拟请求数据
        request_data = {
            "poetry_id": str(uuid.uuid4()),
            "generation_type": random.choice(["teacher_teaching", "student_creative"]),
            "style": random.choice(["ink_wash", "gongbi", "oil_painting"]),
            "size": "1024x1024",
            "quality": "standard",
            "user_description": f"Test request {request_id}"
        }
        
        start_time = time.time()
        
        try:
            async with session.post(
                f"{self.base_url}/api/poetry-images/generate",
                json=request_data,
                headers={"Authorization": "Bearer test_token"},
                timeout=aiohttp.ClientTimeout(total=30)
            ) as response:
                response_time = time.time() - start_time
                
                if response.status == 200:
                    data = await response.json()
                    return {
                        'request_id': request_id,
                        'response_time': response_time,
                        'status': 'success',
                        'task_id': data.get('task_id')
                    }
                else:
                    return {
                        'request_id': request_id,
                        'response_time': response_time,
                        'status': 'error',
                        'error': f"HTTP {response.status}"
                    }
        
        except Exception as e:
            response_time = time.time() - start_time
            logger.error(f"Request {request_id} failed: {e}")
            raise
    
    # ========== 负载测试 ==========
    
    async def test_load_performance(
        self,
        duration_seconds: int = 60,
        requests_per_second: int = 10
    ) -> Dict[str, Any]:
        """
        负载测试
        
        Args:
            duration_seconds: 测试持续时间（秒）
            requests_per_second: 每秒请求数
            
        Returns:
            测试结果
        """
        logger.info(f"Starting load test: {requests_per_second} req/s for {duration_seconds}s")
        
        start_time = time.time()
        end_time = start_time + duration_seconds
        
        response_times = []
        success_count = 0
        error_count = 0
        request_count = 0
        
        async with aiohttp.ClientSession() as session:
            while time.time() < end_time:
                batch_start = time.time()
                
                # 发送一批请求
                tasks = []
                for _ in range(requests_per_second):
                    task = self._generate_image_request(session, request_count)
                    tasks.append(task)
                    request_count += 1
                
                # 执行批次
                results = await asyncio.gather(*tasks, return_exceptions=True)
                
                # 统计结果
                for result in results:
                    if isinstance(result, Exception):
                        error_count += 1
                    elif result:
                        success_count += 1
                        response_times.append(result['response_time'])
                
                # 等待到下一秒
                batch_duration = time.time() - batch_start
                if batch_duration < 1.0:
                    await asyncio.sleep(1.0 - batch_duration)
        
        total_time = time.time() - start_time
        
        # 计算统计数据
        test_result = {
            'test_name': 'load_performance',
            'duration_seconds': duration_seconds,
            'target_rps': requests_per_second,
            'total_requests': request_count,
            'success_count': success_count,
            'error_count': error_count,
            'success_rate': (success_count / request_count * 100) if request_count > 0 else 0,
            'actual_rps': request_count / total_time if total_time > 0 else 0,
            'avg_response_time': statistics.mean(response_times) if response_times else 0,
            'min_response_time': min(response_times) if response_times else 0,
            'max_response_time': max(response_times) if response_times else 0,
            'median_response_time': statistics.median(response_times) if response_times else 0,
            'p95_response_time': self._percentile(response_times, 95) if response_times else 0,
            'p99_response_time': self._percentile(response_times, 99) if response_times else 0
        }
        
        logger.info(f"Load test completed: {success_count}/{request_count} successful")
        logger.info(f"Actual RPS: {test_result['actual_rps']:.2f}")
        
        self.test_results['load_performance'] = test_result
        return test_result
    
    # ========== 响应时间测试 ==========
    
    async def test_response_time(
        self,
        num_requests: int = 100
    ) -> Dict[str, Any]:
        """
        响应时间测试
        
        Args:
            num_requests: 请求数量
            
        Returns:
            测试结果
        """
        logger.info(f"Starting response time test: {num_requests} requests")
        
        response_times = []
        
        async with aiohttp.ClientSession() as session:
            for i in range(num_requests):
                try:
                    result = await self._generate_image_request(session, i)
                    if result:
                        response_times.append(result['response_time'])
                except Exception as e:
                    logger.error(f"Request {i} failed: {e}")
        
        # 计算统计数据
        test_result = {
            'test_name': 'response_time',
            'num_requests': num_requests,
            'successful_requests': len(response_times),
            'avg_response_time': statistics.mean(response_times) if response_times else 0,
            'min_response_time': min(response_times) if response_times else 0,
            'max_response_time': max(response_times) if response_times else 0,
            'median_response_time': statistics.median(response_times) if response_times else 0,
            'stdev_response_time': statistics.stdev(response_times) if len(response_times) > 1 else 0,
            'p50_response_time': self._percentile(response_times, 50) if response_times else 0,
            'p75_response_time': self._percentile(response_times, 75) if response_times else 0,
            'p90_response_time': self._percentile(response_times, 90) if response_times else 0,
            'p95_response_time': self._percentile(response_times, 95) if response_times else 0,
            'p99_response_time': self._percentile(response_times, 99) if response_times else 0
        }
        
        logger.info(f"Response time test completed")
        logger.info(f"Average: {test_result['avg_response_time']:.2f}s")
        logger.info(f"P95: {test_result['p95_response_time']:.2f}s")
        logger.info(f"P99: {test_result['p99_response_time']:.2f}s")
        
        self.test_results['response_time'] = test_result
        return test_result
    
    # ========== 缓存性能测试 ==========
    
    def test_cache_performance(self) -> Dict[str, Any]:
        """
        测试缓存性能
        
        Returns:
            测试结果
        """
        logger.info("Starting cache performance test")
        
        from image_cache_service import image_cache_service
        from models import ImageGenerationType, ImageStyle
        
        # 测试提示词缓存
        prompt_cache_times = []
        for i in range(100):
            start = time.time()
            
            # 写入缓存
            image_cache_service.cache_prompt_result(
                poetry_id=str(uuid.uuid4()),
                generation_type=ImageGenerationType.TEACHER_TEACHING,
                style=ImageStyle.INK_WASH,
                prompt_data={'prompt': f'test prompt {i}'}
            )
            
            prompt_cache_times.append(time.time() - start)
        
        # 测试缓存读取
        cache_read_times = []
        for i in range(100):
            start = time.time()
            
            image_cache_service.get_cached_prompt(
                poetry_id=str(uuid.uuid4()),
                generation_type=ImageGenerationType.TEACHER_TEACHING,
                style=ImageStyle.INK_WASH
            )
            
            cache_read_times.append(time.time() - start)
        
        # 获取缓存统计
        cache_stats = image_cache_service.get_cache_statistics()
        
        test_result = {
            'test_name': 'cache_performance',
            'avg_write_time': statistics.mean(prompt_cache_times) * 1000,  # 转换为毫秒
            'avg_read_time': statistics.mean(cache_read_times) * 1000,
            'p95_write_time': self._percentile(prompt_cache_times, 95) * 1000,
            'p95_read_time': self._percentile(cache_read_times, 95) * 1000,
            'cache_statistics': cache_stats
        }
        
        logger.info(f"Cache performance test completed")
        logger.info(f"Average write time: {test_result['avg_write_time']:.2f}ms")
        logger.info(f"Average read time: {test_result['avg_read_time']:.2f}ms")
        
        self.test_results['cache_performance'] = test_result
        return test_result
    
    # ========== 数据库查询性能测试 ==========
    
    def test_database_query_performance(self) -> Dict[str, Any]:
        """
        测试数据库查询性能
        
        Returns:
            测试结果
        """
        logger.info("Starting database query performance test")
        
        from database import get_db
        from image_query_optimizer import ImageQueryOptimizer
        
        db = next(get_db())
        optimizer = ImageQueryOptimizer(db)
        
        # 测试用户图像列表查询
        user_list_times = []
        for i in range(50):
            start = time.time()
            
            try:
                optimizer.get_user_images_optimized(
                    user_id=uuid.uuid4(),
                    page=1,
                    page_size=20
                )
            except:
                pass
            
            user_list_times.append(time.time() - start)
        
        # 测试版本历史查询
        version_query_times = []
        for i in range(50):
            start = time.time()
            
            try:
                optimizer.get_image_versions_optimized(
                    image_id=uuid.uuid4()
                )
            except:
                pass
            
            version_query_times.append(time.time() - start)
        
        # 测试统计查询
        stats_query_times = []
        for i in range(20):
            start = time.time()
            
            try:
                optimizer.get_user_generation_stats_optimized(
                    user_id=uuid.uuid4(),
                    days=30
                )
            except:
                pass
            
            stats_query_times.append(time.time() - start)
        
        test_result = {
            'test_name': 'database_query_performance',
            'user_list_query': {
                'avg_time': statistics.mean(user_list_times) * 1000,
                'p95_time': self._percentile(user_list_times, 95) * 1000,
                'num_queries': len(user_list_times)
            },
            'version_query': {
                'avg_time': statistics.mean(version_query_times) * 1000,
                'p95_time': self._percentile(version_query_times, 95) * 1000,
                'num_queries': len(version_query_times)
            },
            'stats_query': {
                'avg_time': statistics.mean(stats_query_times) * 1000,
                'p95_time': self._percentile(stats_query_times, 95) * 1000,
                'num_queries': len(stats_query_times)
            }
        }
        
        logger.info(f"Database query performance test completed")
        logger.info(f"User list query avg: {test_result['user_list_query']['avg_time']:.2f}ms")
        logger.info(f"Version query avg: {test_result['version_query']['avg_time']:.2f}ms")
        logger.info(f"Stats query avg: {test_result['stats_query']['avg_time']:.2f}ms")
        
        self.test_results['database_query_performance'] = test_result
        return test_result
    
    # ========== 工具方法 ==========
    
    def _percentile(self, data: List[float], percentile: int) -> float:
        """计算百分位数"""
        if not data:
            return 0
        sorted_data = sorted(data)
        index = int(len(sorted_data) * percentile / 100)
        return sorted_data[min(index, len(sorted_data) - 1)]
    
    def generate_report(self) -> Dict[str, Any]:
        """生成测试报告"""
        
        report = {
            'test_suite': 'Image Generation Performance Tests',
            'timestamp': datetime.utcnow().isoformat(),
            'results': self.test_results,
            'summary': {
                'total_tests': len(self.test_results),
                'tests_passed': len([r for r in self.test_results.values() if r.get('success_rate', 0) > 90]),
                'overall_status': 'PASS' if all(
                    r.get('success_rate', 0) > 90 for r in self.test_results.values()
                ) else 'FAIL'
            }
        }
        
        return report
    
    def save_report(self, filename: str = None):
        """保存测试报告到文件"""
        
        if filename is None:
            filename = f"performance_test_report_{int(time.time())}.json"
        
        report = self.generate_report()
        
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(report, f, indent=2, ensure_ascii=False)
        
        logger.info(f"Test report saved to {filename}")
        return filename


# ========== 主测试函数 ==========

async def run_all_tests():
    """运行所有性能测试"""
    
    tester = ImageGenerationPerformanceTest()
    
    logger.info("=" * 80)
    logger.info("Starting Image Generation Performance Test Suite")
    logger.info("=" * 80)
    
    try:
        # 1. 并发生成测试
        logger.info("\n[1/5] Running concurrent generation test...")
        await tester.test_concurrent_generation(num_concurrent=10, total_requests=50)
        
        # 2. 负载测试（较短时间用于快速测试）
        logger.info("\n[2/5] Running load performance test...")
        await tester.test_load_performance(duration_seconds=30, requests_per_second=5)
        
        # 3. 响应时间测试
        logger.info("\n[3/5] Running response time test...")
        await tester.test_response_time(num_requests=50)
        
        # 4. 缓存性能测试
        logger.info("\n[4/5] Running cache performance test...")
        tester.test_cache_performance()
        
        # 5. 数据库查询性能测试
        logger.info("\n[5/5] Running database query performance test...")
        tester.test_database_query_performance()
        
        # 生成并保存报告
        logger.info("\n" + "=" * 80)
        logger.info("Generating test report...")
        report = tester.generate_report()
        
        logger.info("\n=== TEST SUMMARY ===")
        logger.info(f"Total tests: {report['summary']['total_tests']}")
        logger.info(f"Tests passed: {report['summary']['tests_passed']}")
        logger.info(f"Overall status: {report['summary']['overall_status']}")
        
        # 保存报告
        report_file = tester.save_report()
        logger.info(f"\nDetailed report saved to: {report_file}")
        
        logger.info("\n" + "=" * 80)
        logger.info("Performance Test Suite Completed")
        logger.info("=" * 80)
        
        return report
        
    except Exception as e:
        logger.error(f"Test suite failed with error: {e}", exc_info=True)
        raise


def run_quick_test():
    """运行快速性能测试（用于CI/CD）"""
    
    async def quick_tests():
        tester = ImageGenerationPerformanceTest()
        
        logger.info("Running quick performance tests...")
        
        # 只运行缓存和数据库测试（不需要API服务器）
        tester.test_cache_performance()
        tester.test_database_query_performance()
        
        report = tester.generate_report()
        logger.info(f"Quick test completed: {report['summary']['overall_status']}")
        
        return report
    
    return asyncio.run(quick_tests())


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == "--quick":
        # 快速测试模式
        run_quick_test()
    else:
        # 完整测试模式
        asyncio.run(run_all_tests())
