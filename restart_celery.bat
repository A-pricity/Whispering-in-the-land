@echo off
echo ========================================
echo 正在重启 Celery Worker...
echo ========================================
echo.

REM 查找并终止所有 Python 进程（包括 celery worker）
echo [1/3] 正在停止现有的 Celery Worker 进程...
taskkill /F /IM celery.exe 2>nul
taskkill /F /FI "WINDOWTITLE eq Celery Worker*" 2>nul
timeout /t 3 /nobreak >nul

echo.
echo [2/3] 正在启动新的 Celery Worker...
cd backend
start "Celery Worker" cmd /k "poetry run celery -A tasks worker --loglevel=info --pool=solo"

echo.
echo [3/3] 等待 Worker 启动...
timeout /t 3 /nobreak >nul

echo.
echo ========================================
echo Celery Worker 已重启！
echo ========================================
echo.
echo 请检查新打开的窗口确认 Worker 正常运行。
echo 窗口标题应该是 "Celery Worker"
echo.
pause
