import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MAX_INPUT = 12000
MAX_SUBJECT = 300
MAX_BODY = 65536
RETENTION_DAYS = 30
MAX_HISTORY = 200
ANALYTICS_LIMIT = 500

def database_path():
    return Path(os.environ.get("PHISHGUARD_DB", str(ROOT / "data" / "scans.sqlite3")))

def notifications_enabled():
    return os.environ.get("NOTIFICATIONS_ENABLED", "false").lower() == "true"
