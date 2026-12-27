from datetime import datetime, timedelta, timezone
from typing import Optional

from .config import TOOL_CALL_LOG
from .database import get_connection
from .models import Approval, Job, ToolCall


def create_approval(job_id: int, command_content: str, risk_level: str = "low") -> int:
    conn = get_connection()
    try:
        expires_at = (datetime.now(timezone.utc) + timedelta(minutes=30)).isoformat()
        cur = conn.execute(
            "INSERT INTO approvals (job_id, command_content, risk_level, status, created_at, expires_at) VALUES (?, ?, ?, 'pending', ?, ?)",
            (job_id, command_content, risk_level, datetime.now(timezone.utc).isoformat(), expires_at),
        )
        conn.commit()
        return cur.lastrowid
    finally:
        conn.close()


def get_approval(approval_id: int) -> Optional[Approval]:
    conn = get_connection()
    try:
        row = conn.execute("SELECT * FROM approvals WHERE id = ?", (approval_id,)).fetchone()
        return Approval(**dict(row)) if row else None
    finally:
        conn.close()


def respond_to_approval(approval_id: int, action: str, responded_by: Optional[str] = None) -> bool:
    conn = get_connection()
    try:
        row = conn.execute("SELECT * FROM approvals WHERE id = ? AND status = 'pending'", (approval_id,)).fetchone()
        if not row:
            return False
        status = "approved" if action == "approve" else "denied"
        conn.execute(
            "UPDATE approvals SET status = ?, responded_at = ? WHERE id = ?",
            (status, datetime.now(timezone.utc).isoformat(), approval_id),
        )
        conn.commit()
        return True
    finally:
        conn.close()


def is_approved(approval_id: int) -> bool:
    approval = get_approval(approval_id)
    return approval is not None and approval.status == "approved"


def log_tool_call(
    message_id: int,
    agent: str,
    tool_name: str,
    args: str,
    result: str,
    risk_level: str,
    approved: int,
    log_path: str,
) -> int:
    conn = get_connection()
    try:
        cur = conn.execute(
            "INSERT INTO tool_calls (message_id, agent, tool_name, args, result, risk_level, approved, executed_at, log_path) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                message_id,
                agent,
                tool_name,
                args,
                result,
                risk_level,
                1 if approved else 0,
                datetime.now(timezone.utc).isoformat(),
                log_path,
            ),
        )
        conn.commit()
        TOOL_CALL_LOG.parent.mkdir(parents=True, exist_ok=True)
        with open(TOOL_CALL_LOG, "a", encoding="utf-8") as f:
            f.write(
                f"{datetime.now(timezone.utc).isoformat()} | {agent} | {tool_name} | "
                f"approved={approved} | risk={risk_level} | args={args} | result={result}\n"
            )
        return cur.lastrowid
    finally:
        conn.close()
