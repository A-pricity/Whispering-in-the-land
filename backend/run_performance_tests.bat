@echo off
REM 运行图像生成性能测试脚本

echo ========================================
echo 图像生成性能测试
echo ========================================
echo.

REM 激活虚拟环境（如果存在）
if exist venv\Scripts\activate.bat (
    call venv\Scripts\activate.bat
)

echo 选择测试模式:
echo 1. 快速测试 (仅缓存和数据库)
echo 2. 完整测试 (包含API并发测试)
echo.

set /p choice="请输入选择 (1 或 2): "

if "%choice%"=="1" (
    echo.
    echo 运行快速性能测试...
    python test_image_performance.py --quick
) else if "%choice%"=="2" (
    echo.
    echo 运行完整性能测试...
    echo 注意: 需要确保后端服务器正在运行
    python test_image_performance.py
) else (
    echo 无效选择，退出
    exit /b 1
)

echo.
echo ========================================
echo 测试完成
echo ========================================
pause
