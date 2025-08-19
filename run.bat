@echo off
echo WebSpy - 网站分析工具
echo ======================
echo.

REM Check Python version
python --version 2>NUL
if errorlevel 1 (
    echo 错误: 未找到 Python，请先安装 Python 3.8+
    pause
    exit /b 1
)

REM Check if virtual environment exists
if not exist "venv" (
    echo 创建虚拟环境...
    python -m venv venv
)

REM Activate virtual environment
echo 激活虚拟环境...
call venv\Scripts\activate.bat

REM Install requirements
echo 安装依赖包...
pip install -q -r requirements.txt

REM Check if .env file exists
if not exist ".env" (
    echo 提示: 未找到 .env 文件，使用默认配置
    echo       可以复制 .env.example 到 .env 并修改配置
)

REM Start the application
echo.
echo 启动 WebSpy...
echo 访问地址: http://localhost:5000
echo 按 Ctrl+C 停止应用
echo.

python app.py
pause