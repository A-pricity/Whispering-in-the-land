#!/bin/bash

echo "Starting Poetry Image Generation Worker..."

# 激活虚拟环境（如果存在）
if [ -f "venv/bin/activate" ]; then
    source venv/bin/activate
fi

# 启动图像生成Worker
python celery_image_worker.py