@echo off
chcp 65001 >nul
echo === 数据迁移工具后端服务安装脚本 ===
echo.

REM 检查Python是否安装
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo ❌ Python3 未安装，请先安装Python3.8+
    pause
    exit /b 1
)

for /f "delims=" %%v in ('python --version 2^>^&1') do set PYTHON_VERSION=%%v
echo ✅ %PYTHON_VERSION%

REM 创建虚拟环境
if not exist "venv" (
    echo 📦 创建虚拟环境...
    python -m venv venv
)

REM 激活虚拟环境
echo 🔧 激活虚拟环境...
call venv\Scripts\activate.bat

REM 安装依赖
echo 📥 安装项目依赖...
pip install -r requirements.txt

echo.
echo 🎉 安装完成！
echo.
echo 📖 使用说明:
echo 1. 激活虚拟环境: venv\Scripts\activate.bat
echo 2. 启动服务: python run.py
echo 3. 访问API文档: http://localhost:8100/docs
echo.
pause