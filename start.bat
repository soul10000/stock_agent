@echo off
REM AI股票智能体启动脚本 (Windows)

echo ========================================
echo AI股票智能体系统
echo ========================================
echo.

REM 检查.env文件
if not exist .env (
    echo 警告: 未找到.env文件！
    echo 请复制.env.example为.env并配置API密钥
    echo.
    pause
    exit /b 1
)

echo 正在启动后端API服务...
start "Backend API" python -m backend.main

timeout /t 3 /nobreak >nul

echo 正在启动前端界面...
start "Frontend" streamlit run frontend/streamlit_app.py

echo.
echo ========================================
echo 启动完成！
echo 后端API: http://localhost:8000
echo 前端界面: http://localhost:8501
echo API文档: http://localhost:8000/docs
echo ========================================
echo.
pause
