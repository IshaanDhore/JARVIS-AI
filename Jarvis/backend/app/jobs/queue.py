import threading
from typing import Callable, Dict, Optional

from ..database import get_connection
from ..models import Job


class JobQueue:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._running = False
        self._current_job: Optional[Job] = None

    def enqueue(self, agent: str, input_data: str) -> int:
        conn = get_connection()
        try:
            cur = conn.execute(
                "INSERT INTO jobs (agent, status, input, created_at) VALUES (?, 'pending', ?, datetime('now'))",
                (agent, input_data),
            )
            conn.commit()
            return cur.lastrowid
        finally:
            conn.close()

    def claim_next(self) -> Optional[Job]:
        conn = get_connection()
        try:
            row = conn.execute(
                "SELECT * FROM jobs WHERE status = 'pending' ORDER BY created_at ASC LIMIT 1"
            ).fetchone()
            if not row:
                return None
            job = Job(**dict(row))
            conn.execute("UPDATE jobs SET status = 'running', started_at = datetime('now') WHERE id = ?", (job.id,))
            conn.commit()
            return job
        finally:
            conn.close()

    def complete(self, job_id: int, output: str) -> None:
        conn = get_connection()
        try:
            conn.execute(
                "UPDATE jobs SET status = 'completed', output = ?, finished_at = datetime('now') WHERE id = ?",
                (output, job_id),
            )
            conn.commit()
        finally:
            conn.close()

    def fail(self, job_id: int, error: str) -> None:
        conn = get_connection()
        try:
            conn.execute(
                "UPDATE jobs SET status = 'failed', output = ?, finished_at = datetime('now') WHERE id = ?",
                (error, job_id),
            )
            conn.commit()
        finally:
            conn.close()
