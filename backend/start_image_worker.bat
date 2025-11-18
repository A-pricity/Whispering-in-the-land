@echo off
echo Starting Poetry Image Generation Worker...

REM 激活虚拟环境（如果存在）
if exist venv\Scripts\activate.bat (
    call venv\Scripts\activate.bat
)

REM 启动图像生成Worker
python celery_image_worker.py

pause