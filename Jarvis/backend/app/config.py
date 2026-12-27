import os
from pathlib import Path
from typing import List

import yaml
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
LOGS_DIR = BASE_DIR / "logs"
UPLOADS_DIR = DATA_DIR / "uploads"
MODELS_DIR = DATA_DIR / "models"
DB_PATH = DATA_DIR / "jarvis.db"
TOOL_CALL_LOG = LOGS_DIR / "tool_calls.log"

CONFIG_PATH = BASE_DIR / "config.yaml"


def load_config() -> dict:
    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


_CONFIG = load_config()

OLLAMA_HOST = os.getenv("OLLAMA_HOST", _CONFIG.get("ollama", {}).get("host", "http://localhost:11434"))
MODEL_NAME = os.getenv("MODEL_NAME", _CONFIG.get("model", {}).get("name", "qwen3:4b"))
MODEL_THINK = os.getenv("MODEL_THINK", str(_CONFIG.get("model", {}).get("think", False))).lower() == "true"
MODEL_NUM_CTX = int(os.getenv("MODEL_NUM_CTX", _CONFIG.get("model", {}).get("num_ctx", 4096)))

SERVER_HOST = os.getenv("SERVER_HOST", _CONFIG.get("server", {}).get("host", "0.0.0.0"))
SERVER_PORT = int(os.getenv("SERVER_PORT", _CONFIG.get("server", {}).get("port", 8000)))

ALLOWED_FOLDERS = [Path(p) for p in _CONFIG.get("folders", {}).get("allowed", [])]
SECRET_KEY = os.getenv("SECRET_KEY", "change-me-in-production")

for d in (DATA_DIR, LOGS_DIR, UPLOADS_DIR, MODELS_DIR):
    d.mkdir(parents=True, exist_ok=True)
