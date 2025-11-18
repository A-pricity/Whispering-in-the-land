@echo off
chcp 65001 >nul
echo ========================================
echo 部编人教版古诗词批量导入工具
echo ========================================
echo.

cd backend

echo 正在导入诗词数据...
echo.

python scripts/import_primary_poetry.py %1

echo.
echo 按任意键退出...
pause >nul
