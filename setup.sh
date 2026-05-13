#!/bin/bash
# Toutiao-Auto-Master 一键安装脚本
set -e

echo "========================================"
echo "  Toutiao-Auto-Master 安装"
echo "  今日头条 AI 自动化系统"
echo "========================================"
echo ""

# Python 版本检查
python3 --version
echo ""

# 安装依赖
echo "📦 安装 Python 依赖..."
pip3 install -r requirements.txt -q

# 安装 Playwright 浏览器
echo "🌐 安装 Chromium 浏览器..."
python3 -m playwright install chromium

# 创建配置文件
if [ ! -f .env ]; then
    cp .env.example .env
    echo "⚙️  已创建 .env 文件，请编辑填入你的 DeepSeek API Key"
fi

# 创建数据目录
mkdir -p data/{screenshots,images,articles,output}

echo ""
echo "========================================"
echo "  ✅ 安装完成!"
echo "========================================"
echo ""
echo "  下一步:"
echo "  1. 编辑 .env 填入 DEEPSEEK_API_KEY"
echo "  2. python main.py login    # 登录头条号"
echo "  3. python main.py scan     # 开始扫描仿写"
echo ""
