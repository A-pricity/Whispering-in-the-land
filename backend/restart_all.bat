@echo off
echo ========================================
echo Restarting All Backend Services...
echo ========================================

echo [1/5] Stopping existing processes...
taskkill /F /IM uvicorn.exe 2>nul
taskkill /F /IM celery.exe 2>nul
timeout /t 2 /nobreak >nul

echo [2/5] Starting Redis (if not running)...
net start Redis 2>nul
if %errorlevel% neq 0 (
    echo Redis is already running or not installed as a service
)

echo [3/5] Starting FastAPI server...
cd /d "%~dp0"
start "FastAPI Server" cmd /k "call venv\Scripts\activate && python -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload"
timeout /t 3 /nobreak >nul

echo [4/5] Starting Celery worker...
start "Celery Worker" cmd /k "call venv\Scripts\activate && celery -A tasks worker --loglevel=info --pool=solo"
timeout /t 2 /nobreak >nul

echo [5/5] All services started!

echo ========================================
echo Backend Services Restarted Successfully!
echo ========================================
echo.
echo Check the following windows:
echo - "FastAPI Server" - Should show "Application startup complete"
echo - "Celery Worker" - Should show "celery@... ready"
echo.
pause
