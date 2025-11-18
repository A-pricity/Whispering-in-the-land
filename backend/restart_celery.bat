@echo off
echo ========================================
echo Restarting Celery Worker...
echo ========================================

echo [1/3] Stopping existing Celery processes...
taskkill /F /IM celery.exe 2>nul
timeout /t 2 /nobreak >nul

echo [2/3] Starting Celery worker...
cd /d "%~dp0"
start "Celery Worker" cmd /k "call venv\Scripts\activate && celery -A tasks worker --loglevel=info --pool=solo"

echo [3/3] Waiting for worker to start...
timeout /t 3 /nobreak >nul

echo ========================================
echo Celery Worker restarted!
echo ========================================
echo Check the "Celery Worker" window to verify it's running.
pause
