"""集中管理設定。可改用環境變數覆寫。"""
from __future__ import annotations

import os
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent
DATA_DIR = ROOT_DIR / "data"
MEDIA_DIR = DATA_DIR / "media"
DATA_DIR.mkdir(parents=True, exist_ok=True)
MEDIA_DIR.mkdir(parents=True, exist_ok=True)

GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")

GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-2.0-flash")


def require_gemini_key() -> str:
    if not GEMINI_API_KEY:
        raise RuntimeError(
            "GEMINI_API_KEY 未設定。請在環境變數中設置，例如：\n"
            '  Windows PowerShell: $env:GEMINI_API_KEY="你的key"\n'
            '  bash: export GEMINI_API_KEY="你的key"\n'
            "或建立 .env (參考 .env.example) 後使用 dotenv 載入。"
        )
    return GEMINI_API_KEY

HASHTAGS = [
    "肯德基",
    "kfc",
    "kfctaiwan",
    "肯德基蛋撻",
    "肯德基咔啦脆雞",
    "肯德基外送",
    "kfctw",
    "kfc台灣",
]

PROFILES = ["kfctaiwan", "kfc"]

MAX_POSTS_PER_TAG = int(os.environ.get("MAX_POSTS_PER_TAG", "0"))
MAX_POSTS_PER_PROFILE = int(os.environ.get("MAX_POSTS_PER_PROFILE", "0"))
MAX_TOTAL_POSTS = int(os.environ.get("MAX_TOTAL_POSTS", "0"))

DOWNLOAD_VIDEOS = os.environ.get("DOWNLOAD_VIDEOS", "1") == "1"
DOWNLOAD_PICTURES = os.environ.get("DOWNLOAD_PICTURES", "1") == "1"

REQUEST_SLEEP = float(os.environ.get("REQUEST_SLEEP", "2.5"))
REQUEST_SLEEP_JITTER = float(os.environ.get("REQUEST_SLEEP_JITTER", "1.5"))
COOL_DOWN_AFTER_429 = float(os.environ.get("COOL_DOWN_AFTER_429", "300"))
RESUME = os.environ.get("RESUME", "1") == "1"

VOLUME_WEIGHTS = {
    "post": 10,
    "like": 3,
    "comment": 5,
}

IG_USERNAME = os.environ.get("IG_USERNAME", "")
IG_PASSWORD = os.environ.get("IG_PASSWORD", "")
IG_SESSION_FILE = os.environ.get("IG_SESSION_FILE", "")

POSTS_JSON = DATA_DIR / "posts.json"
ANALYSIS_JSON = DATA_DIR / "analysis.json"
VOLUME_JSON = DATA_DIR / "volume.json"
SUMMARY_CSV = DATA_DIR / "summary.csv"
REPORT_HTML = DATA_DIR / "report.html"
