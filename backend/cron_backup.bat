@echo off
REM 定时备份脚本 (Windows版本)
REM 用于Windows任务计划程序，自动备份数据库和文件

REM 设置脚本目录
cd /d "%~dp0"

REM 日志文件
set LOG_FILE=logs\backup.log
if not exist logs mkdir logs

REM 记录日志函数
echo [%date% %time%] ========== Starting scheduled backup ========== >> %LOG_FILE%

REM 激活虚拟环境（如果存在）
if exist venv\Scripts\activate.bat (
    call venv\Scripts\activate.bat
    echo [%date% %time%] Virtual environment activated >> %LOG_FILE%
) else if exist ..\venv\Scripts\activate.bat (
    call ..\venv\Scripts\activate.bat
    echo [%date% %time%] Virtual environment activated >> %LOG_FILE%
)

REM 备份数据库
echo [%date% %time%] Starting database backup... >> %LOG_FILE%
python backup_database.py backup --keep-days 7
if %errorlevel% equ 0 (
    echo [%date% %time%] Database backup completed successfully >> %LOG_FILE%
) else (
    echo [%date% %time%] ERROR: Database backup failed >> %LOG_FILE%
)

REM 备份文件（完整备份，每周一次）
for /f "tokens=1" %%a in ('powershell -command "(Get-Date).DayOfWeek.value__"') do set DAY_OF_WEEK=%%a

if "%DAY_OF_WEEK%"=="1" (
    echo [%date% %time%] Starting full file backup (weekly)... >> %LOG_FILE%
    python backup_files.py backup --keep-days 30
    if %errorlevel% equ 0 (
        echo [%date% %time%] Full file backup completed successfully >> %LOG_FILE%
    ) else (
        echo [%date% %time%] ERROR: Full file backup failed >> %LOG_FILE%
    )
) else (
    REM 增量备份（每天）
    echo [%date% %time%] Starting incremental file backup... >> %LOG_FILE%
    python backup_files.py incremental --keep-days 30
    if %errorlevel% equ 0 (
        echo [%date% %time%] Incremental file backup completed successfully >> %LOG_FILE%
    ) else (
        echo [%date% %time%] ERROR: Incremental file backup failed >> %LOG_FILE%
    )
)

echo [%date% %time%] ========== Backup completed ========== >> %LOG_FILE%
echo. >> %LOG_FILE%
