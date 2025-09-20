@echo off
echo AutoKMR 自动化录制系统 - Web启动脚本
echo.

REM 激活虚拟环境
echo 激活虚拟环境...
call autokmr_env\Scripts\activate.bat

REM 启动Web应用
echo 启动Web应用...
echo 访问地址: http://127.0.0.1:5000
echo 按 Ctrl+C 停止服务器
echo.

python -m automation_recording_system --mode web --host 0.0.0.0

pause