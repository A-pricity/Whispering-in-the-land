@echo off
echo Running Image Generation Task Tests...

REM 激活虚拟环境（如果存在）
if exist venv\Scripts\activate.bat (
    call venv\Scripts\activate.bat
)

REM 运行测试
python run_image_generation_tests.py %*

pause