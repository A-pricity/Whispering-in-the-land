@echo off
REM 成就系统迁移脚本 - Windows批处理文件
REM 
REM 此脚本用于执行成就系统的数据库迁移
REM 
REM 使用方式：
REM   migrate_achievements.bat              - 执行完整迁移（包括追溯解锁）
REM   migrate_achievements.bat --skip-unlock - 执行迁移但跳过追溯解锁
REM   migrate_achievements.bat --unlock-only - 仅执行追溯解锁

echo ================================================================================
echo Achievement System Migration
echo ================================================================================
echo.

REM 检查是否在 backend 目录
if not exist "models.py" (
    echo Error: This script must be run from the backend directory
    echo Please cd to the backend directory and try again
    pause
    exit /b 1
)

REM 检查 Python 是否可用
python --version >nul 2>&1
if errorlevel 1 (
    echo Error: Python is not installed or not in PATH
    pause
    exit /b 1
)

REM 检查虚拟环境
if exist "venv\Scripts\activate.bat" (
    echo Activating virtual environment...
    call venv\Scripts\activate.bat
) else (
    echo Warning: Virtual environment not found at venv\Scripts\activate.bat
    echo Continuing with system Python...
)

REM 执行迁移脚本
echo.
echo Running migration script...
echo.

if "%1"=="" (
    python migrate_achievement_system.py
) else (
    python migrate_achievement_system.py %*
)

if errorlevel 1 (
    echo.
    echo ================================================================================
    echo Migration failed!
    echo ================================================================================
    pause
    exit /b 1
)

echo.
echo ================================================================================
echo Migration completed successfully!
echo ================================================================================
echo.
pause
