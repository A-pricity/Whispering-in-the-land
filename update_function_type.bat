@echo off
chcp 65001 >nul
echo ========================================
echo FunctionType枚举更新工具
echo ========================================
echo.
echo 本工具将添加以下功能类型支持：
echo   - speech_synthesis (语音合成)
echo   - speech_recognition (语音识别)
echo.
echo ========================================
echo.

cd backend

venv\Scripts\python.exe scripts\update_function_type.py

echo.
echo 按任意键退出...
pause >nul
