@echo off
chcp 65001 >nul
echo ==========================================
echo 创建 PostgreSQL 数据库
echo ==========================================
echo.

REM 尝试常见的 PostgreSQL 安装路径
set PSQL_PATH=""

if exist "C:\Program Files\PostgreSQL\16\bin\psql.exe" (
    set PSQL_PATH="C:\Program Files\PostgreSQL\16\bin\psql.exe"
) else if exist "C:\Program Files\PostgreSQL\15\bin\psql.exe" (
    set PSQL_PATH="C:\Program Files\PostgreSQL\15\bin\psql.exe"
) else if exist "C:\Program Files\PostgreSQL\14\bin\psql.exe" (
    set PSQL_PATH="C:\Program Files\PostgreSQL\14\bin\psql.exe"
) else if exist "C:\Program Files\PostgreSQL\13\bin\psql.exe" (
    set PSQL_PATH="C:\Program Files\PostgreSQL\13\bin\psql.exe"
)

if %PSQL_PATH%=="" (
    echo 错误: 未找到 PostgreSQL 安装
    echo 请手动使用 pgAdmin 创建数据库 'poetry_platform'
    echo.
    pause
    exit /b 1
)

echo 找到 PostgreSQL: %PSQL_PATH%
echo.
echo 请输入 PostgreSQL 超级用户 (postgres) 的密码:
echo.

REM 创建数据库
%PSQL_PATH% -U postgres -c "CREATE DATABASE poetry_platform;"
if %ERRORLEVEL% EQU 0 (
    echo.
    echo ✓ 数据库 'poetry_platform' 创建成功！
) else (
    echo.
    echo 注意: 如果数据库已存在，可以忽略此错误
)

echo.
pause
