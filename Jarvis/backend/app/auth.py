import secrets
from datetime import datetime, timedelta, timezone
from typing import Optional

from .config import SECRET_KEY
from .database import get_connection


def generate_pairing_code() -> str:
    return secrets.token_urlsafe(8)


def generate_token() -> str:
    return secrets.token_urlsafe(32)


def store_pairing_code(code: str, device_hint: str, expires_minutes: int = 10) -> None:
    conn = get_connection()
    try:
        expires_at = (datetime.now(timezone.utc) + timedelta(minutes=expires_minutes)).isoformat()
        conn.execute(
            "INSERT INTO pairing_codes (code, device_hint, created_at, expires_at) VALUES (?, ?, ?, ?)",
            (code, device_hint, datetime.now(timezone.utc).isoformat(), expires_at),
        )
        conn.commit()
    finally:
        conn.close()


def consume_pairing_code(code: str) -> Optional[dict]:
    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT * FROM pairing_codes WHERE code = ? AND used_at IS NULL AND expires_at > ?",
            (code, datetime.now(timezone.utc).isoformat()),
        ).fetchone()
        if not row:
            return None
        conn.execute("UPDATE pairing_codes SET used_at = ? WHERE code = ?", (datetime.now(timezone.utc).isoformat(), code))
        conn.commit()
        return dict(row)
    finally:
        conn.close()


def register_device(name: str, token: str) -> int:
    conn = get_connection()
    try:
        cur = conn.execute(
            "INSERT INTO devices (name, token, paired_at, last_seen) VALUES (?, ?, ?, ?)",
            (name, token, datetime.now(timezone.utc).isoformat(), datetime.now(timezone.utc).isoformat()),
        )
        conn.commit()
        return cur.lastrowid
    finally:
        conn.close()


def verify_token(token: str) -> bool:
    if not token:
        return False
    conn = get_connection()
    try:
        row = conn.execute("SELECT id FROM devices WHERE token = ?", (token,)).fetchone()
        if row:
            conn.execute("UPDATE devices SET last_seen = ? WHERE id = ?", (datetime.now(timezone.utc).isoformat(), row["id"]))
            conn.commit()
            return True
        return False
    finally:
        conn.close()
