@echo off
echo 激活虚拟环境...
call venv\Scripts\activate.bat

echo 启动数据迁移工具后端服务...
python main.py
pause
