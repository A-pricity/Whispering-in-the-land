"""
测试运行脚本
运行所有单元测试并生成覆盖率报告
"""
import sys
import pytest


def run_all_tests():
    """运行所有测试"""
    print("=" * 70)
    print("运行所有单元测试")
    print("=" * 70)
    
    # 运行测试
    args = [
        "-v",  # 详细输出
        "--tb=short",  # 简短的traceback
        "-m", "unit",  # 只运行单元测试
        "--disable-warnings",  # 禁用警告
    ]
    
    result = pytest.main(args)
    
    if result == 0:
        print("\n" + "=" * 70)
        print("✓ 所有测试通过！")
        print("=" * 70)
    else:
        print("\n" + "=" * 70)
        print("✗ 部分测试失败")
        print("=" * 70)
    
    return result


def run_specific_tests(test_file):
    """运行特定测试文件"""
    print(f"运行测试文件: {test_file}")
    result = pytest.main(["-v", test_file])
    return result


def run_with_coverage():
    """运行测试并生成覆盖率报告"""
    print("=" * 70)
    print("运行测试并生成覆盖率报告")
    print("=" * 70)
    
    try:
        import pytest_cov
    except ImportError:
        print("警告: pytest-cov 未安装，无法生成覆盖率报告")
        print("请运行: pip install pytest-cov")
        return run_all_tests()
    
    args = [
        "-v",
        "--cov=.",
        "--cov-report=html",
        "--cov-report=term",
        "--cov-report=term-missing",
        "-m", "unit"
    ]
    
    result = pytest.main(args)
    
    if result == 0:
        print("\n" + "=" * 70)
        print("✓ 测试完成！覆盖率报告已生成到 htmlcov/ 目录")
        print("=" * 70)
    
    return result


if __name__ == "__main__":
    if len(sys.argv) > 1:
        if sys.argv[1] == "--coverage":
            sys.exit(run_with_coverage())
        else:
            sys.exit(run_specific_tests(sys.argv[1]))
    else:
        sys.exit(run_all_tests())
