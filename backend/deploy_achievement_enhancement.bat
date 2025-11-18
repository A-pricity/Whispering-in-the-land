@echo off
REM 成就系统增强部署脚本 (Windows)
REM Achievement System Enhancement Deployment Script (Windows)

echo ================================================================================
echo 成就系统增强部署
echo Achievement System Enhancement Deployment
echo ================================================================================
echo.

REM 检查是否在 backend 目录
if not exist "main.py" (
    echo Error: Please run this script from the backend directory
    echo 错误：请在 backend 目录下运行此脚本
    pause
    exit /b 1
)

REM 激活虚拟环境（如果存在）
if exist "venv\Scripts\activate.bat" (
    echo Activating virtual environment...
    call venv\Scripts\activate.bat
)

echo.
echo 选择部署模式 / Select deployment mode:
echo 1. 完整部署 (Full deployment with retroactive unlock)
echo 2. 跳过追溯解锁 (Skip retroactive unlock)
echo 3. 仅检查 (Dry run - check only)
echo.

set /p choice="请输入选项 / Enter choice (1-3): "

if "%choice%"=="1" (
    echo.
    echo 执行完整部署...
    echo Executing full deployment...
    python deploy_achievement_enhancement.py
) else if "%choice%"=="2" (
    echo.
    echo 执行部署（跳过追溯解锁）...
    echo Executing deployment (skipping retroactive unlock)...
    python deploy_achievement_enhancement.py --skip-retroactive
) else if "%choice%"=="3" (
    echo.
    echo 执行检查模式...
    echo Executing dry run...
    python deploy_achievement_enhancement.py --dry-run
) else (
    echo.
    echo 无效选项 / Invalid choice
    pause
    exit /b 1
)

echo.
echo ================================================================================
echo 部署完成 / Deployment completed
echo ================================================================================
echo.
echo 请查看部署报告文件 deployment_report_*.txt
echo Please check the deployment report file deployment_report_*.txt
echo.

pause
