from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class ChatSend(BaseModel):
    conversation_id: int
    content: str


class ApprovalRespond(BaseModel):
    approval_id: int
    action: str  # "approve" or "deny"


class ToolCallResult(BaseModel):
    ok: bool
    result: Any = None
    error: Optional[str] = None


class TelemetryPoint(BaseModel):
    metric: str
    value: float


class ErrorResponse(BaseModel):
    code: str
    message: str


class TokenExchange(BaseModel):
    code: str


class TokenResponse(BaseModel):
    token: str
