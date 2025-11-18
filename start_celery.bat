@echo off
chcp 65001 >nul
echo ==========================================
echo 启动 Celery Worker
echo ==========================================
echo.

cd backend
call venv\Scripts\activate

echo 正在启动 Celery Worker...
echo.

celery -A tasks.celery_app worker --loglevel=info --pool=solo

pause
