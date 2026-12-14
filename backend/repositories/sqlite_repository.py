import sqlite3
import time
from contextlib import contextmanager
from pathlib import Path

class SQLiteRepository:
    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.connection() as db:
            db.execute("""CREATE TABLE IF NOT EXISTS scans (
                owner TEXT NOT NULL, scan_id TEXT NOT NULL, category TEXT NOT NULL,
                risk_score INTEGER NOT NULL CHECK(risk_score BETWEEN 0 AND 100),
                classification TEXT NOT NULL, timestamp TEXT NOT NULL,
                expires_at INTEGER NOT NULL, PRIMARY KEY(owner, scan_id))""")
            db.execute("CREATE INDEX IF NOT EXISTS scans_owner_time ON scans(owner, timestamp DESC)")
            db.execute("CREATE INDEX IF NOT EXISTS scans_expiry ON scans(expires_at)")

    @contextmanager
    def connection(self):
        db = sqlite3.connect(self.path, timeout=5)
        db.row_factory = sqlite3.Row
        try:
            with db:
                yield db
        finally:
            db.close()

    def health(self):
        with self.connection() as db:
            db.execute("SELECT 1 FROM scans LIMIT 1").fetchone()

    def save(self, owner, record):
        with self.connection() as db:
            db.execute("DELETE FROM scans WHERE expires_at <= ?", (int(time.time()),))
            db.execute("INSERT INTO scans VALUES (?, ?, ?, ?, ?, ?, ?)", (
                owner, record["scan_id"], record["category"], record["risk_score"],
                record["classification"], record["timestamp"], record["expires_at"]))

    def recent(self, owner, limit):
        with self.connection() as db:
            rows = db.execute("""SELECT scan_id, category, risk_score, classification, timestamp, expires_at
                FROM scans WHERE owner=? AND expires_at>? ORDER BY timestamp DESC, scan_id DESC LIMIT ?""",
                (owner, int(time.time()), limit)).fetchall()
            return [dict(row) for row in rows]
