from contextlib import asynccontextmanager

import asyncio
import json
import os
from pathlib import Path
from typing import Any, Dict, List, Optional

import ollama
import psutil
from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from . import events
from .approvals import (
    create_approval,
    get_approval,
    is_approved,
    log_tool_call,
    respond_to_approval,
)
from .config import MODEL_NAME
from .database import get_connection, init_db
from .jobs.queue import JobQueue
from .ollama_client import OllamaClient
from .tools.base import get_tool, list_tools
from .schema import TokenExchange, TokenResponse

@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    ollama_client.ensure_model()
    asyncio.create_task(_broadcast_telemetry())
    yield


app = FastAPI(title="JARVIS Agent OS - Phase 1", lifespan=lifespan)

ollama_client = OllamaClient()
job_queue = JobQueue()

TOOL_SCHEMAS = [t.to_schema() for t in list_tools()]

SYSTEM_PROMPT = """You are JARVIS, a local AI assistant. You have access to two safe tools:
- read_file: read the contents of a file from an allowed folder
- list_dir: list the contents of a directory in an allowed folder

Only use tools when the user asks you to read or list files. Never run commands outside these tools.
All file access is restricted to configured folders.
"""

# Pending chats waiting for approval, keyed by approval_id
pending_chats: Dict[str, dict] = {}


async def _broadcast_telemetry() -> None:
    while True:
        try:
            cpu = psutil.cpu_percent(interval=0.1)
            mem = psutil.virtual_memory()
            ram_used = round(mem.used / (1024 ** 3), 1)
            ram_total = round(mem.total / (1024 ** 3), 1)

            # Try to get VRAM from nvidia-smi
            vram_used = 0.0
            vram_total = 4.0
            try:
                import subprocess
                result = subprocess.run(
                    ["nvidia-smi", "--query-gpu=memory.used,memory.total", "--format=csv,noheader,nounits"],
                    capture_output=True, text=True, timeout=5,
                )
                if result.returncode == 0:
                    parts = result.stdout.strip().split(", ")
                    vram_used = round(float(parts[0]) / 1024, 1)
                    vram_total = round(float(parts[1]) / 1024, 1)
            except Exception:
                pass

            payload = {
                "type": "system.limits",
                "vram": vram_used,
                "ram": ram_used,
                "cpu": cpu,
            }
            await events.manager.broadcast(payload)

            await asyncio.sleep(3)
        except Exception:
            await asyncio.sleep(3)


@app.get("/health")
def health() -> Dict[str, str]:
    return {"status": "ok"}


@app.get("/pairing-code")
def pairing_code() -> Dict[str, str]:
    import secrets

    from .auth import generate_pairing_code, store_pairing_code

    code = generate_pairing_code()
    store_pairing_code(code, "terminal-client")
    return {"code": code}


@app.post("/exchange-token")
def exchange_token(payload: TokenExchange) -> TokenResponse:
    from .auth import consume_pairing_code, generate_token, register_device

    row = consume_pairing_code(payload.code)
    if not row:
        raise HTTPException(status_code=400, detail="Invalid or expired pairing code")

    token = generate_token()
    register_device("terminal-client", token)
    return TokenResponse(token=token)


def _create_conversation() -> int:
    conn = get_connection()
    try:
        cur = conn.execute(
            "INSERT INTO conversations (device_id, title, created_at, updated_at) "
            "VALUES (NULL, 'Terminal Chat', datetime('now'), datetime('now'))"
        )
        conn.commit()
        return cur.lastrowid
    finally:
        conn.close()


def _save_message(conversation_id: int, role: str, content: str) -> int:
    conn = get_connection()
    try:
        cur = conn.execute(
            "INSERT INTO messages (conversation_id, role, content, model, created_at) "
            "VALUES (?, ?, ?, ?, datetime('now'))",
            (conversation_id, role, content, MODEL_NAME),
        )
        conn.commit()
        return cur.lastrowid
    finally:
        conn.close()


async def _send(websocket: WebSocket, message: Dict[str, Any]) -> None:
    await events.manager.send_personal(websocket, message)


async def _run_tool_and_followup(
    websocket: WebSocket,
    conversation_id: int,
    message_id: int,
    assistant_message: Dict[str, Any],
    tool_calls: List[Dict[str, Any]],
) -> None:
    messages: List[Dict[str, Any]] = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "assistant", "content": assistant_message.get("content", ""), "tool_calls": tool_calls},
    ]

    for tc in tool_calls:
        fn = tc.get("function", {})
        tool_name = fn.get("name")
        raw_args = fn.get("arguments", "{}")
        try:
            args = json.loads(raw_args) if isinstance(raw_args, str) else raw_args
        except json.JSONDecodeError:
            args = {}

        tool = get_tool(tool_name)
        approval_id = str(
            create_approval(
                job_id=0,
                command_content=json.dumps({"tool": tool_name, "args": args}),
                risk_level=tool.risk_level,
            )
        )

        await _send(
            websocket,
            {
                "type": "tool.call.approval_required",
                "approval_id": int(approval_id),
                "tool": tool_name,
                "args": args,
                "risk_level": tool.risk_level,
            },
        )

        pending_chats[approval_id] = {
            "websocket": websocket,
            "conversation_id": conversation_id,
            "message_id": message_id,
            "messages": messages,
            "tool_calls": tool_calls,
            "current_index": 0,
            "results": [],
        }
        return  # Wait for approval.respond


async def _resume_after_approval(approval_id: str, approved: bool) -> None:
    pending = pending_chats.pop(approval_id, None)
    if not pending:
        return

    websocket = pending["websocket"]
    conversation_id = pending["conversation_id"]
    message_id = pending["message_id"]
    messages = pending["messages"]
    tool_calls = pending["tool_calls"]
    index = pending["current_index"]
    results = pending["results"]

    if not approved:
        await _send(
            websocket,
            {
                "type": "chat.message",
                "role": "assistant",
                "content": "I need your approval to run the tool. Please approve to continue.",
                "conversation_id": conversation_id,
            },
        )
        await _send(websocket, {"type": "chat.done", "conversation_id": conversation_id})
        return

    tc = tool_calls[index]
    fn = tc.get("function", {})
    tool_name = fn.get("name")
    raw_args = fn.get("arguments", "{}")
    try:
        args = json.loads(raw_args) if isinstance(raw_args, str) else raw_args
    except json.JSONDecodeError:
        args = {}

    tool = get_tool(tool_name)
    try:
        result = tool.execute(args)
        result_str = json.dumps(result) if not isinstance(result, str) else result
        ok = True
    except Exception as exc:
        result_str = f"Error: {exc}"
        ok = False

    log_tool_call(
        message_id=message_id,
        agent="JARVIS",
        tool_name=tool_name,
        args=json.dumps(args),
        result=result_str,
        risk_level=tool.risk_level,
        approved=1 if ok and is_approved(approval_id) else 0,
        log_path="",
    )

    results.append({"tool": tool_name, "result": result_str, "ok": ok})
    messages.append({"role": "tool", "tool_call_id": tc.get("id", ""), "content": result_str})

    if index + 1 < len(tool_calls):
        pending_chats[approval_id] = {
            "websocket": websocket,
            "conversation_id": conversation_id,
            "message_id": message_id,
            "messages": messages,
            "tool_calls": tool_calls,
            "current_index": index + 1,
            "results": results,
        }
        # Re-issue approval for next tool
        fn2 = tool_calls[index + 1].get("function", {})
        raw_args2 = fn2.get("arguments", "{}")
        try:
            args2 = json.loads(raw_args2) if isinstance(raw_args2, str) else raw_args2
        except json.JSONDecodeError:
            args2 = {}
        tool2 = get_tool(fn2.get("name"))
        new_aid = str(
            create_approval(
                job_id=0,
                command_content=json.dumps({"tool": tool2.name, "args": args2}),
                risk_level=tool2.risk_level,
            )
        )
        await _send(
            websocket,
            {
                "type": "tool.call.approval_required",
                "approval_id": int(new_aid),
                "tool": tool2.name,
                "args": args2,
                "risk_level": tool2.risk_level,
            },
        )
        pending_chats[new_aid] = pending_chats.pop(approval_id)
        pending_chats[new_aid]["approval_id"] = new_aid
        return

    # All tools done, get final response from model
    try:
        follow_up = ollama_client.chat(messages)
        final_content = follow_up.get("message", {}).get("content", "Done.")
    except Exception as exc:
        final_content = f"Error generating response: {exc}"

    _save_message(conversation_id, "assistant", final_content)
    await _send(
        websocket,
        {
            "type": "chat.message",
            "role": "assistant",
            "content": final_content,
            "conversation_id": conversation_id,
        },
    )
    await _send(
        websocket,
        {
            "type": "chat.done",
            "conversation_id": conversation_id,
            "tokens": follow_up.get("eval_count", 0),
            "latency_ms": follow_up.get("latency_ms", 0),
        },
    )


async def _handle_chat(websocket: WebSocket, conversation_id: int, content: str) -> None:
    _save_message(conversation_id, "user", content)
    await _send(
        websocket,
        {"type": "chat.message", "conversation_id": conversation_id, "role": "user", "content": content},
    )

    messages: List[Dict[str, str]] = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": content},
    ]

    try:
        response = ollama_client.chat(messages, tools=TOOL_SCHEMAS)
        message = response.get("message", {})
        tool_calls = message.get("tool_calls") or []

        if tool_calls:
            await _run_tool_and_followup(
                websocket, conversation_id, 0, message, tool_calls
            )
        else:
            final_content = message.get("content", "")
            _save_message(conversation_id, "assistant", final_content)
            await _send(
                websocket,
                {
                    "type": "chat.message",
                    "role": "assistant",
                    "content": final_content,
                    "conversation_id": conversation_id,
                },
            )
            await _send(
                websocket,
                {
                    "type": "chat.done",
                    "conversation_id": conversation_id,
                    "tokens": response.get("eval_count", 0),
                    "latency_ms": response.get("latency_ms", 0),
                },
            )
    except Exception as exc:
        await _send(websocket, {"type": "error", "code": "chat_error", "message": str(exc)})


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket) -> None:
    await events.manager.connect(websocket)
    try:
        while True:
            raw = await websocket.receive_text()
            try:
                data = json.loads(raw)
            except json.JSONDecodeError:
                await _send(websocket, {"type": "error", "code": "invalid_json", "message": "Invalid JSON"})
                continue

            msg_type = data.get("type")

            if msg_type == "auth":
                from .auth import verify_token

                token = data.get("token", "")
                if verify_token(token):
                    events.manager.mark_authenticated(websocket)
                    await _send(websocket, {"type": "auth.ok"})
                else:
                    await _send(
                        websocket,
                        {"type": "auth.fail", "code": "invalid_token", "message": "Invalid or missing token"},
                    )
                continue

            if not events.manager.is_authenticated(websocket):
                await _send(
                    websocket,
                    {"type": "auth.fail", "code": "not_authenticated", "message": "Authentication required"},
                )
                continue

            if msg_type == "chat.send":
                conversation_id = data.get("conversation_id")
                content = data.get("content", "")
                if not conversation_id:
                    conversation_id = _create_conversation()
                await _handle_chat(websocket, conversation_id, content)

            elif msg_type == "approval.respond":
                approval_id = str(data.get("approval_id"))
                action = data.get("action")
                if respond_to_approval(int(approval_id), action):
                    await _send(
                        websocket,
                        {"type": "approval.responded", "approval_id": approval_id, "status": action},
                    )
                    await _resume_after_approval(approval_id, action == "approve")
                else:
                    await _send(
                        websocket,
                        {"type": "error", "code": "approval_not_found", "message": "Approval not found or already resolved"},
                    )

            elif msg_type == "stop.all":
                await _send(websocket, {"type": "stop.all.ack"})

            elif msg_type == "ping":
                await _send(websocket, {"type": "pong"})

            else:
                await _send(
                    websocket,
                    {"type": "error", "code": "unknown_type", "message": f"Unknown message type: {msg_type}"},
                )

    except WebSocketDisconnect:
        pass
    finally:
        events.manager.disconnect(websocket)


# Serve built frontend (production desktop mode)
FRONTEND_DIST = Path(__file__).resolve().parent.parent / "dist"
if FRONTEND_DIST.exists():
    app.mount("/assets", StaticFiles(directory=str(FRONTEND_DIST / "assets")), name="assets")

    @app.get("/")
    async def spa_root():
        return FileResponse(str(FRONTEND_DIST / "index.html"))

    @app.get("/{full_path:path}")
    async def spa_fallback(full_path: str):
        if full_path.startswith(("api", "ws", "health", "pairing-code", "exchange-token")):
            raise HTTPException(status_code=404)
        return FileResponse(str(FRONTEND_DIST / "index.html"))
