@echo off
echo ========================================
echo Restarting FastAPI Server...
echo ========================================

echo [1/3] Stopping existing server processes...
taskkill /F /IM uvicorn.exe 2>nul
timeout /t 2 /nobreak >nul

echo [2/3] Starting FastAPI server...
cd /d "%~dp0"
start "FastAPI Server" cmd /k "call venv\Scripts\activate && python -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload"

echo [3/3] Waiting for server to start...
timeout /t 3 /nobreak >nul

echo ========================================
echo FastAPI Server restarted!
echo ========================================
echo Check the new window titled "FastAPI Server" to verify it's running.
pause
