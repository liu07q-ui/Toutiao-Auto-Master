"""核心配置 — 从 .env 加载"""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

# 加载 .env
_env_file = BASE_DIR / ".env"
if _env_file.exists():
    with open(_env_file) as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, _, val = line.partition("=")
            key, val = key.strip(), val.strip().strip('"').strip("'")
            if key not in os.environ:
                os.environ[key] = val

# 目录
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)
SCREENSHOTS_DIR = DATA_DIR / "screenshots"
SCREENSHOTS_DIR.mkdir(parents=True, exist_ok=True)
ARTICLES_DIR = DATA_DIR / "articles"
ARTICLES_DIR.mkdir(parents=True, exist_ok=True)
DB_PATH = DATA_DIR / "toutiao.db"

# API 配置
DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY", "")
DEEPSEEK_MODEL = os.getenv("DEEPSEEK_MODEL", "deepseek-chat")
DEEPSEEK_BASE_URL = "https://api.deepseek.com/v1"
DEEPSEEK_MAX_TOKENS = 4096
DEEPSEEK_TEMPERATURE = 0.7

# 头条账号（可选，二维码登录不需要）
TOUTIAO_USERNAME = os.getenv("TOUTIAO_USERNAME", "")
TOUTIAO_PASSWORD = os.getenv("TOUTIAO_PASSWORD", "")

# 浏览器配置
BROWSER_HEADLESS = os.getenv("BROWSER_HEADLESS", "false").lower() == "true"
BROWSER_IDLE_TIMEOUT_SEC = int(os.getenv("BROWSER_IDLE_TIMEOUT_SEC", "900"))
