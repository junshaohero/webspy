#!/bin/bash

# WebSpy Startup Script

echo "WebSpy - 网站分析工具"
echo "======================"
echo ""

# Check Python version
python_version=$(python3 --version 2>&1)
if [[ $? -ne 0 ]]; then
    echo "错误: 未找到 Python 3，请先安装 Python 3.8+"
    exit 1
fi
echo "检测到: $python_version"

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "创建虚拟环境..."
    python3 -m venv venv
fi

# Activate virtual environment
echo "激活虚拟环境..."
source venv/bin/activate

# Install requirements
echo "安装依赖包..."
pip install -q -r requirements.txt

# Check if .env file exists
if [ ! -f ".env" ]; then
    echo "提示: 未找到 .env 文件，使用默认配置"
    echo "      可以复制 .env.example 到 .env 并修改配置"
fi

# Start the application
echo ""
echo "启动 WebSpy..."
echo "访问地址: http://localhost:5000"
echo "按 Ctrl+C 停止应用"
echo ""

python app.py