@echo off
REM ============================================
REM 自动化部署脚本 - Windows
REM ============================================

setlocal enabledelayedexpansion

echo ============================================
echo   诗词里的山河 - 自动化部署脚本
echo ============================================
echo.

REM 检查Docker是否安装
where docker >nul 2>nul
if %errorlevel% neq 0 (
    echo [ERROR] Docker未安装，请先安装Docker Desktop
    exit /b 1
)

REM 检查Docker Compose是否安装
where docker-compose >nul 2>nul
if %errorlevel% neq 0 (
    echo [ERROR] Docker Compose未安装，请先安装Docker Compose
    exit /b 1
)

echo [INFO] 系统依赖检查通过

REM 检查.env文件
if not exist .env (
    echo [ERROR] .env文件不存在
    echo [INFO] 请复制.env.example为.env并填写配置
    echo [INFO] 命令: copy .env.example .env
    exit /b 1
)

echo [INFO] 环境变量配置检查通过

REM 创建必要的目录
echo [INFO] 创建必要的目录...
if not exist backups\postgres mkdir backups\postgres
if not exist backups\uploads mkdir backups\uploads
if not exist logs mkdir logs

REM 备份数据
echo [INFO] 备份现有数据...
docker ps -a | findstr poetry_postgres >nul 2>nul
if %errorlevel% equ 0 (
    set BACKUP_FILE=backups\postgres\backup_%date:~0,4%%date:~5,2%%date:~8,2%_%time:~0,2%%time:~3,2%%time:~6,2%.sql
    docker exec poetry_postgres pg_dump -U postgres poetry_platform > !BACKUP_FILE!
    echo [INFO] 数据库备份完成: !BACKUP_FILE!
) else (
    echo [WARN] 未找到运行中的数据库容器，跳过备份
)

REM 停止现有服务
echo [INFO] 停止现有服务...
docker-compose down
echo [INFO] 服务已停止

REM 构建镜像
echo [INFO] 构建Docker镜像...
set BUILD_DATE=%date:~0,4%-%date:~5,2%-%date:~8,2%T%time:~0,2%:%time:~3,2%:%time:~6,2%Z
docker-compose build --no-cache
if %errorlevel% neq 0 (
    echo [ERROR] 镜像构建失败
    exit /b 1
)
echo [INFO] 镜像构建完成

REM 启动服务
echo [INFO] 启动服务...
docker-compose up -d
if %errorlevel% neq 0 (
    echo [ERROR] 服务启动失败
    exit /b 1
)

echo [INFO] 等待服务启动...
timeout /t 10 /nobreak >nul

REM 运行数据库迁移
echo [INFO] 运行数据库迁移...
docker-compose exec -T backend alembic upgrade head
if %errorlevel% neq 0 (
    echo [ERROR] 数据库迁移失败
    exit /b 1
)
echo [INFO] 数据库迁移完成

REM 初始化数据
echo [INFO] 初始化基础数据...
docker-compose exec -T backend python init_basic_data.py
docker-compose exec -T backend python init_achievements.py
echo [INFO] 基础数据初始化完成

REM 健康检查
echo [INFO] 执行健康检查...
curl -f http://localhost:8000/health >nul 2>nul
if %errorlevel% equ 0 (
    echo [INFO] 后端服务健康检查通过
) else (
    echo [ERROR] 后端服务健康检查失败
    exit /b 1
)

REM 显示服务状态
echo.
echo [INFO] 服务状态:
docker-compose ps

echo.
echo [INFO] 访问地址:
echo   前端: http://localhost:80
echo   后端API: http://localhost:8000
echo   API文档: http://localhost:8000/docs
echo   Flower监控: http://localhost:5555

echo.
echo [INFO] 查看日志命令:
echo   所有服务: docker-compose logs -f
echo   后端服务: docker-compose logs -f backend
echo   Celery Worker: docker-compose logs -f celery_worker

echo.
echo [INFO] 部署完成！

endlocal
