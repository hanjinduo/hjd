import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


def _path(name: str, default: Path) -> Path:
    raw = os.getenv(name)
    path = Path(raw).expanduser() if raw else default
    if not path.is_absolute():
        path = BASE_DIR / path
    return path.resolve()


QIANWEN_API_KEY = os.getenv("QIANWEN_API_KEY", "").strip()
QIANWEN_BASE_URL = os.getenv(
    "QIANWEN_BASE_URL", "https://dashscope.aliyuncs.com/compatible-mode/v1"
).strip()
QIANWEN_MODEL = os.getenv("QIANWEN_MODEL", "qwen-plus").strip()

EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "BAAI/bge-base-zh-v1.5").strip()
CHROMA_DIR = _path("CHROMA_DIR", BASE_DIR / "chroma_db")
SOURCE_DIR = _path("SOURCE_DIR", BASE_DIR / "data")
STATIC_DIR = _path("STATIC_DIR", BASE_DIR / "static")

CORS_ORIGINS = [
    item.strip()
    for item in os.getenv("CORS_ORIGINS", "*").split(",")
    if item.strip()
]
