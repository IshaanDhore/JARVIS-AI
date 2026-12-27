from dataclasses import dataclass
from typing import Optional


@dataclass
class Conversation:
    id: Optional[int]
    device_id: Optional[int]
    title: Optional[str]
    created_at: Optional[str]
    updated_at: Optional[str]


@dataclass
class Message:
    id: Optional[int]
    conversation_id: int
    role: str
    content: str
    model: Optional[str]
    tokens_in: int
    tokens_out: int
    latency_ms: int
    created_at: Optional[str]


@dataclass
class ToolCall:
    id: Optional[int]
    message_id: Optional[int]
    agent: Optional[str]
    tool_name: str
    args: Optional[str]
    result: Optional[str]
    risk_level: str
    approved: int
    approved_by: Optional[str]
    executed_at: Optional[str]
    log_path: Optional[str]


@dataclass
class Job:
    id: Optional[int]
    agent: str
    status: str
    input: Optional[str]
    output: Optional[str]
    created_at: Optional[str]
    started_at: Optional[str]
    finished_at: Optional[str]


@dataclass
class Approval:
    id: Optional[int]
    job_id: Optional[int]
    command_content: str
    risk_level: str
    status: str
    created_at: Optional[str]
    expires_at: Optional[str]
    responded_at: Optional[str]
