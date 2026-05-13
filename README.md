# Toutiao-Auto-Master

> 今日头条 AI 全自动化系统 — 热榜扫描 → AI 仿写 → 一键发布

[![Python](https://img.shields.io/badge/Python-3.10+-blue)](https://python.org)
[![License](https://img.shields.io/badge/License-MIT-green)](LICENSE)

## 功能

| 功能 | 说明 |
|------|------|
| 🔥 **热榜扫描** | 实时抓取今日头条热榜，发现爆款话题 |
| 🤖 **AI 评测** | DeepSeek 分析文章传播机制、风格特点、仿写价值 |
| ✍️ **AI 仿写** | 以原文为模板仿写全新文章，严格模仿句式语气和收尾方式 |
| 🖼️ **图片去重** | 自动下载处理文章图片，规避头条哈希查重 |
| 📤 **一键发布** | Playwright 自动化发布到头条号后台 |

## 快速开始

### 1. 安装

```bash
git clone https://github.com/liu07q-ui/Toutiao-Auto-Master.git
cd Toutiao-Auto-Master
bash setup.sh
```

### 2. 配置

编辑 `.env` 文件，填入 DeepSeek API Key：

```env
DEEPSEEK_API_KEY=sk-your-key-here
```

获取 API Key: https://platform.deepseek.com

### 3. 使用

```bash
# 登录头条号（二维码）
python main.py login

# 扫描热榜 + AI 仿写
python main.py scan

# 扫描前20条，只看80分以上的
python main.py scan --top 20 --min-score 80

# 查看状态
python main.py status
```

## 工作流程

```
热榜 API → 浏览器找真实文章 → 抓取原文 → AI 评测
    ↓
  评分 ≥ 70 → AI 仿写 → 保存结果
    ↓
  人工审核 → 一键发布
```

## AI 评测维度

- **传播机制**: 争议 / 共鸣 / 猎奇 / 实用 / 情感 / 信息差
- **目标人群**: 谁会看？谁会转发？
- **文章风格**: 新闻体 / 故事体 / 测评体 / 清单体 / 图文流
- **仿写价值**: 0-100 综合评分

## 文件结构

```
Toutiao-Auto-Master/
├── main.py                # CLI 入口
├── toutiao/
│   ├── hot_list.py        # 热榜抓取（纯 API）
│   ├── scraper.py         # 文章抓取（HTTP + 浏览器）
│   ├── pipeline.py        # AI 仿写流水线
│   ├── publisher.py       # 自动发布
│   ├── img_utils.py       # 图片去重处理
│   └── login.py           # 二维码登录
├── ai/
│   └── deepseek.py        # DeepSeek API 封装
├── core/
│   ├── config.py          # 配置管理
│   └── logger.py          # 日志
├── data/                  # 运行时数据
├── setup.sh               # 一键安装
├── requirements.txt
└── .env.example
```

## 技术栈

- **AI**: DeepSeek API（chat / chat_json）
- **浏览器**: Playwright Chromium
- **图片**: Pillow
- **HTML 解析**: BeautifulSoup / lxml
- **HTTP**: httpx async

## 购买与支持

如需定制功能或技术支持，请联系作者。
Tg...@LEaavziuu
---

**⚠️ 免责声明**: 本工具仅供学习和合法用途。使用者应遵守平台服务条款，自行承担使用风险。
