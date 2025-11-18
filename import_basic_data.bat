@echo off
chcp 65001 >nul
echo ========================================
echo 基础数据批量导入工具
echo ========================================
echo.
echo 本工具将导入以下基础数据：
echo   - 学段数据（小学、初中、高中）
echo   - 教材版本（18个版本）
echo   - 成就数据（21个成就，使用emoji图标）
echo.
echo ========================================
echo.

cd backend

echo 正在导入基础数据...
echo.

venv\Scripts\python.exe scripts\import_basic_data.py %1

echo.
echo 按任意键退出...
pause >nul
