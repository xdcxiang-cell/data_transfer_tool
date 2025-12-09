#!/bin/bash

echo "激活虚拟环境..."
source venv/bin/activate

echo "启动数据迁移工具后端服务..."
python main.py
