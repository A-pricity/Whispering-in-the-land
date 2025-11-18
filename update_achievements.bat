@echo off
chcp 65001 >nul
echo ========================================
echo 成就数据更新工具
echo ========================================
echo.
echo 本工具将：
echo   1. 删除所有现有成就数据
echo   2. 导入新的成就数据（21个）
echo   3. 修正触发条件格式和图标
echo.
echo 警告：此操作将删除现有成就数据！
echo ========================================
echo.

cd backend

echo yes | venv\Scripts\python.exe scripts\update_achievements.py

echo.
echo 按任意键退出...
pause >nul
