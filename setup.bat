@echo off
REM 诗词里的山河古诗文AI教辅备课平台 - Windows初始化脚本

echo ==========================================
echo 诗词里的山河古诗文AI教辅备课平台
echo 项目初始化脚本 (Windows)
echo ==========================================
echo.

REM 检查Docker是否安装
docker --version >nul 2>&1
if errorlevel 1 (
    echo 错误: Docker未安装，请先安装Docker Desktop
    pause
    exit /b 1
)

REM 检查Docker Compose是否安装
docker-compose --version >nul 2>&1
if errorlevel 1 (
    echo 错误: Docker Compose未安装
    pause
    exit /b 1
)

REM 创建.env文件
if not exist .env (
    echo 创建.env文件...
    copy .env.example .env
    echo 请手动编辑.env文件，设置安全的密码和密钥
    echo.
) else (
    echo .env文件已存在
)

REM 创建必要的目录
echo 创建必要的目录...
if not exist backend\uploads\syllabi mkdir backend\uploads\syllabi
if not exist backend\uploads\avatars mkdir backend\uploads\avatars
if not exist backend\logs mkdir backend\logs
echo 目录创建完成
echo.

REM 启动Docker服务
echo 启动Docker服务...
docker-compose up -d postgres redis

REM 等待数据库启动
echo 等待PostgreSQL启动...
timeout /t 10 /nobreak >nul

REM 构建并启动后端服务
echo.
echo 构建并启动后端服务...
docker-compose up -d --build backend

REM 等待后端服务启动
echo 等待后端服务启动...
timeout /t 5 /nobreak >nul

REM 运行数据库迁移
echo.
echo 运行数据库迁移...
docker-compose exec -T backend alembic upgrade head
echo 数据库迁移完成
echo.

REM 启动Celery服务
echo 启动Celery服务...
docker-compose up -d celery_worker celery_beat
echo Celery服务已启动
echo.

REM 显示服务状态
echo ==========================================
echo 服务状态:
echo ==========================================
docker-compose ps

echo.
echo ==========================================
echo 初始化完成！
echo ==========================================
echo.
echo 访问地址:
echo   - API文档: http://localhost:8000/docs
echo   - 健康检查: http://localhost:8000/health
echo.
echo 常用命令:
echo   - 查看日志: docker-compose logs -f backend
echo   - 停止服务: docker-compose down
echo   - 重启服务: docker-compose restart
echo.
pause
