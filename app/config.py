import os
from pathlib import Path
from dotenv import load_dotenv

# .env ni aniq topib yuklaymiz (kino_bot/.env)
BASE_DIR = Path(__file__).resolve().parent.parent
ENV_PATH = BASE_DIR / ".env"
load_dotenv(dotenv_path=ENV_PATH)

def _require(name: str) -> str:
    value = os.getenv(name, "").strip()
    if not value:
        raise RuntimeError(f"{name} .env ichida yo'q! ({ENV_PATH})")
    return value

BOT_TOKEN = _require("BOT_TOKEN")

DB_PATH = os.getenv("DB_PATH", "kino_bot.db").strip() or "kino_bot.db"

FORCE_CHANNELS_RAW = os.getenv("FORCE_CHANNELS", "").strip()
FORCE_CHANNELS = [int(x.strip()) for x in FORCE_CHANNELS_RAW.split(",") if x.strip()]

FORCE_CHANNEL_LINKS_RAW = os.getenv("FORCE_CHANNEL_LINKS", "").strip()
FORCE_CHANNEL_LINKS = [x.strip() for x in FORCE_CHANNEL_LINKS_RAW.split(",") if x.strip()]

ADMINS_RAW = os.getenv("ADMINS", "").strip()
ADMINS = [int(x.strip()) for x in ADMINS_RAW.split(",") if x.strip()]

STORAGE_CHANNELS_RAW = os.getenv("STORAGE_CHANNELS", "").strip()
STORAGE_CHANNELS = [int(x.strip()) for x in STORAGE_CHANNELS_RAW.split(",") if x.strip()]



