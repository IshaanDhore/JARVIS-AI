import sqlite3
from datetime import datetime, timezone

from .config import DB_PATH


def record(metric: str, value: float) -> None:
    conn = sqlite3.connect(str(DB_PATH))
    try:
        conn.execute(
            "INSERT INTO telemetry (metric, value, recorded_at) VALUES (?, ?, ?)",
            (metric, value, datetime.now(timezone.utc).isoformat()),
        )
        conn.commit()
    finally:
        conn.close()


def get_latest(metric: str) -> float | None:
    conn = sqlite3.connect(str(DB_PATH))
    try:
        row = conn.execute(
            "SELECT value FROM telemetry WHERE metric = ? ORDER BY recorded_at DESC LIMIT 1",
            (metric,),
        ).fetchone()
        return row[0] if row else None
    finally:
        conn.close()
