#!/bin/bash
# AI股票智能体启动脚本 (Linux/Mac)

echo "========================================"
echo "AI股票智能体系统"
echo "========================================"
echo ""

# 检查.env文件
if [ ! -f .env ]; then
    echo "警告: 未找到.env文件！"
    echo "请复制.env.example为.env并配置API密钥"
    echo ""
    exit 1
fi

echo "正在启动后端API服务..."
python -m backend.main &
BACKEND_PID=$!

sleep 3

echo "正在启动前端界面..."
streamlit run frontend/streamlit_app.py &
FRONTEND_PID=$!

echo ""
echo "========================================"
echo "启动完成！"
echo "后端API: http://localhost:8000"
echo "前端界面: http://localhost:8501"
echo "API文档: http://localhost:8000/docs"
echo "========================================"
echo ""
echo "按 Ctrl+C 停止服务"

# 等待信号
trap "kill $BACKEND_PID $FRONTEND_PID; exit" INT TERM
wait
