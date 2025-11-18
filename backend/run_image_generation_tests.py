#!/usr/bin/env python3
"""
图像生成任务测试运行器
"""
import sys
import os
import subprocess
import logging

# 设置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def run_tests():
    """运行图像生成任务测试"""
    try:
        # 确保在正确的目录
        os.chdir(os.path.dirname(os.path.abspath(__file__)))
        
        # 检查pytest是否安装
        try:
            import pytest
        except ImportError:
            logger.error("pytest not installed. Please install it with: pip install pytest")
            return False
        
        # 运行测试
        logger.info("Running image generation task tests...")
        
        # 测试命令
        test_commands = [
            # 运行单元测试
            ["python", "-m", "pytest", "test_image_generation_tasks.py", "-v", "--tb=short", "-m", "unit"],
            
            # 运行异步任务测试
            ["python", "-m", "pytest", "test_image_generation_tasks.py", "-v", "--tb=short", "-m", "async_tasks"],
            
            # 运行所有测试（除了集成测试）
            ["python", "-m", "pytest", "test_image_generation_tasks.py", "-v", "--tb=short", "-m", "not integration"],
        ]
        
        all_passed = True
        
        for i, cmd in enumerate(test_commands, 1):
            logger.info(f"Running test suite {i}/{len(test_commands)}: {' '.join(cmd)}")
            
            result = subprocess.run(cmd, capture_output=True, text=True)
            
            if result.returncode == 0:
                logger.info(f"✅ Test suite {i} passed")
                print(result.stdout)
            else:
                logger.error(f"❌ Test suite {i} failed")
                print(result.stdout)
                print(result.stderr)
                all_passed = False
        
        if all_passed:
            logger.info("🎉 All tests passed!")
            return True
        else:
            logger.error("💥 Some tests failed")
            return False
            
    except Exception as e:
        logger.error(f"Error running tests: {e}")
        return False

def run_specific_test(test_name):
    """运行特定测试"""
    try:
        logger.info(f"Running specific test: {test_name}")
        
        cmd = ["python", "-m", "pytest", "test_image_generation_tasks.py", "-v", "-k", test_name]
        result = subprocess.run(cmd, capture_output=True, text=True)
        
        print(result.stdout)
        if result.stderr:
            print(result.stderr)
        
        return result.returncode == 0
        
    except Exception as e:
        logger.error(f"Error running specific test: {e}")
        return False

def run_coverage():
    """运行测试覆盖率分析"""
    try:
        # 检查coverage是否安装
        try:
            import coverage
        except ImportError:
            logger.error("coverage not installed. Please install it with: pip install coverage")
            return False
        
        logger.info("Running test coverage analysis...")
        
        # 运行覆盖率测试
        cmd = [
            "python", "-m", "coverage", "run", "--source=image_generation_tasks",
            "-m", "pytest", "test_image_generation_tasks.py", "-m", "not integration"
        ]
        
        result = subprocess.run(cmd, capture_output=True, text=True)
        
        if result.returncode == 0:
            # 生成覆盖率报告
            report_cmd = ["python", "-m", "coverage", "report", "-m"]
            report_result = subprocess.run(report_cmd, capture_output=True, text=True)
            
            print("Coverage Report:")
            print(report_result.stdout)
            
            # 生成HTML报告
            html_cmd = ["python", "-m", "coverage", "html"]
            subprocess.run(html_cmd, capture_output=True, text=True)
            
            logger.info("HTML coverage report generated in htmlcov/")
            return True
        else:
            logger.error("Coverage test failed")
            print(result.stderr)
            return False
            
    except Exception as e:
        logger.error(f"Error running coverage: {e}")
        return False

def main():
    """主函数"""
    if len(sys.argv) > 1:
        command = sys.argv[1]
        
        if command == "coverage":
            success = run_coverage()
        elif command == "test":
            if len(sys.argv) > 2:
                test_name = sys.argv[2]
                success = run_specific_test(test_name)
            else:
                success = run_tests()
        else:
            logger.error(f"Unknown command: {command}")
            logger.info("Usage: python run_image_generation_tests.py [coverage|test [test_name]]")
            success = False
    else:
        success = run_tests()
    
    sys.exit(0 if success else 1)

if __name__ == "__main__":
    main()