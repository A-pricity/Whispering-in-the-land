# ============================================
# Makefile - 便捷命令集合
# ============================================

.PHONY: help build up down restart logs clean backup restore deploy dev prod

# 默认目标
help:
	@echo "诗词里的山河 - 可用命令:"
	@echo ""
	@echo "  make build          构建Docker镜像"
	@echo "  make up             启动所有服务"
	@echo "  make down           停止所有服务"
	@echo "  make restart        重启所有服务"
	@echo "  make logs           查看所有服务日志"
	@echo "  make logs-backend   查看后端日志"
	@echo "  make logs-celery    查看Celery日志"
	@echo "  make logs-frontend  查看前端日志"
	@echo "  make clean          清理Docker资源"
	@echo "  make backup         备份数据"
	@echo "  make restore        恢复数据"
	@echo "  make deploy         执行完整部署"
	@echo "  make dev            启动开发环境"
	@echo "  make prod           启动生产环境"
	@echo "  make migrate        运行数据库迁移"
	@echo "  make init-data      初始化基础数据"
	@echo "  make shell-backend  进入后端容器Shell"
	@echo "  make shell-db       进入数据库Shell"
	@echo "  make test           运行测试"
	@echo "  make ps             查看服务状态"
	@echo ""

# 构建镜像
build:
	@echo "构建Docker镜像..."
	docker-compose build

# 启动服务
up:
	@echo "启动所有服务..."
	docker-compose up -d
	@echo "服务已启动"
	@make ps

# 停止服务
down:
	@echo "停止所有服务..."
	docker-compose down
	@echo "服务已停止"

# 重启服务
restart:
	@echo "重启所有服务..."
	docker-compose restart
	@echo "服务已重启"

# 查看日志
logs:
	docker-compose logs -f

logs-backend:
	docker-compose logs -f backend

logs-celery:
	docker-compose logs -f celery_worker

logs-frontend:
	docker-compose logs -f frontend

# 清理资源
clean:
	@echo "清理Docker资源..."
	docker-compose down -v
	docker system prune -f
	@echo "清理完成"

# 备份数据
backup:
	@echo "备份数据..."
	./backup.sh

# 恢复数据
restore:
	@echo "恢复数据..."
	./restore.sh --list

# 完整部署
deploy:
	@echo "执行完整部署..."
	./deploy.sh

# 开发环境
dev:
	@echo "启动开发环境..."
	docker-compose -f docker-compose.dev.yml up -d
	@echo "开发环境已启动"
	docker-compose -f docker-compose.dev.yml ps

# 生产环境
prod:
	@echo "启动生产环境..."
	docker-compose up -d
	@echo "生产环境已启动"
	@make ps

# 数据库迁移
migrate:
	@echo "运行数据库迁移..."
	docker-compose exec backend alembic upgrade head
	@echo "迁移完成"

# 初始化数据
init-data:
	@echo "初始化基础数据..."
	docker-compose exec backend python init_basic_data.py
	docker-compose exec backend python init_achievements.py
	@echo "数据初始化完成"

# 进入后端容器Shell
shell-backend:
	docker-compose exec backend /bin/bash

# 进入数据库Shell
shell-db:
	docker-compose exec postgres psql -U postgres -d poetry_platform

# 运行测试
test:
	@echo "运行测试..."
	docker-compose exec backend pytest -v

# 查看服务状态
ps:
	@echo "服务状态:"
	@docker-compose ps
	@echo ""
	@echo "访问地址:"
	@echo "  前端: http://localhost:80"
	@echo "  后端API: http://localhost:8000"
	@echo "  API文档: http://localhost:8000/docs"
	@echo "  Flower监控: http://localhost:5555"

# 健康检查
health:
	@echo "执行健康检查..."
	@curl -f http://localhost:8000/health && echo "✓ 后端服务正常" || echo "✗ 后端服务异常"
	@curl -f http://localhost:80/health && echo "✓ 前端服务正常" || echo "✗ 前端服务异常"

# 查看资源使用
stats:
	docker stats --no-stream

# 更新应用
update:
	@echo "更新应用..."
	git pull origin main
	@make build
	@make down
	@make up
	@make migrate
	@echo "更新完成"
