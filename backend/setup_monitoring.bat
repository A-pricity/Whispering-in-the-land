@echo off
REM 监控系统快速设置脚本 (Windows版本)

echo ==========================================
echo 诗词平台监控系统设置
echo ==========================================
echo.

REM 创建必要的目录
echo 1. 创建备份目录...
if not exist backups\database mkdir backups\database
if not exist backups\files mkdir backups\files
if not exist logs mkdir logs
echo √ 目录创建完成
echo.

REM 检查Python依赖
echo 2. 检查Python依赖...
python -c "import prometheus_client" 2>nul
if %errorlevel% equ 0 (
    echo √ prometheus-client 已安装
) else (
    echo × prometheus-client 未安装
    echo   运行: pip install prometheus-client
)
echo.

REM 测试数据库连接
echo 3. 测试数据库连接...
python -c "from database import engine; engine.connect()" 2>nul
if %errorlevel% equ 0 (
    echo √ 数据库连接成功
) else (
    echo × 数据库连接失败
    echo   请检查 .env 文件中的 DATABASE_URL 配置
)
echo.

REM 测试Redis连接
echo 4. 测试Redis连接...
python -c "from redis_client import test_redis_connection; test_redis_connection()" 2>nul
if %errorlevel% equ 0 (
    echo √ Redis连接成功
) else (
    echo × Redis连接失败
    echo   请检查 .env 文件中的 REDIS_URL 配置
)
echo.

REM 创建测试备份
echo 5. 创建测试备份...
set /p BACKUP="是否创建测试备份？(y/n) "
if /i "%BACKUP%"=="y" (
    echo   创建数据库备份...
    python backup_database.py backup --keep-days 7
    if %errorlevel% equ 0 (
        echo   √ 数据库备份成功
    ) else (
        echo   × 数据库备份失败
    )
    
    echo   创建文件备份...
    python backup_files.py backup --keep-days 30
    if %errorlevel% equ 0 (
        echo   √ 文件备份成功
    ) else (
        echo   × 文件备份失败
    )
)
echo.

REM 设置定时任务
echo 6. 设置定时任务...
echo 要设置自动备份，请按照以下步骤：
echo.
echo   1. 按 Win + R，输入 taskschd.msc
echo   2. 点击"创建基本任务"
echo   3. 名称：诗词平台自动备份
echo   4. 触发器：每天
echo   5. 时间：凌晨2:00
echo   6. 操作：启动程序
echo   7. 程序：%cd%\cron_backup.bat
echo.
set /p TASK="是否现在打开任务计划程序？(y/n) "
if /i "%TASK%"=="y" (
    taskschd.msc
)
echo.

REM 显示监控端点
echo ==========================================
echo 监控端点：
echo ==========================================
echo.
echo 基础健康检查:
echo   http://localhost:8000/health
echo.
echo 详细健康检查:
echo   http://localhost:8000/api/v1/monitoring/health/detailed
echo.
echo Prometheus指标:
echo   http://localhost:8000/metrics
echo.
echo AI服务监控:
echo   http://localhost:8000/api/v1/monitoring/ai-services
echo.
echo 系统统计:
echo   http://localhost:8000/api/v1/monitoring/stats
echo.
echo ==========================================
echo 设置完成！
echo ==========================================
echo.
echo 查看完整文档: MONITORING_AND_BACKUP_GUIDE.md
echo.
pause
