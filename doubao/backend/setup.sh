#!/bin/bash

echo "=== 数据迁移工具后端服务安装脚本 ==="

# 检查Python是否安装
if ! command -v python3 &> /dev/null; then
    echo "❌ Python3 未安装，请先安装Python3.8+"
    exit 1
fi

echo "✅ Python3 版本: $(python3 --version)"

# 创建虚拟环境
if [ ! -d "venv" ]; then
    echo "📦 创建虚拟环境..."
    python3 -m venv venv
fi

# 激活虚拟环境
echo "🔧 激活虚拟环境..."
source venv/bin/activate

# 安装依赖
echo "📥 安装项目依赖..."
pip install -r requirements.txt

echo ""
echo "🎉 安装完成！"
echo ""
echo "📖 使用说明:"
echo "1. 激活虚拟环境: source venv/bin/activate"
echo "2. 启动服务: python run.py"
echo "3. 访问API文档: http://localhost:8100/docs"
echo ""