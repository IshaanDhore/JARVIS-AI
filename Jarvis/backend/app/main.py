from contextlib import asynccontextmanager

import asyncio
import json
import os
import re
from pathlib import Path
from typing import Any, Dict, List, Optional

import ollama
import psutil
from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect, UploadFile, File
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
from .schema import TokenExchange, TokenResponse
from .tools.base import get_tool, list_tools
from .tools import WebSearchTool, WeatherTool, ReminderTool, FileWriteTool, ScreenReadTool, AppLaunchTool
from .voice.stt import STT
from .voice.tts import TTS
from .voice.wakeword import WakeWordDetector
from .omniroute import OmniRoute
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
stt = STT()
tts = TTS()
wakeword = WakeWordDetector(wake_word="hey jarvis")
omniroute = OmniRoute()

# Register extended tools
TOOL_SCHEMAS = [t.to_schema() for t in list_tools()]

SYSTEM_PROMPT = """You are JARVIS, a local AI assistant. You have access to these tools:
- read_file: read the contents of a file from an allowed folder
- list_dir: list the contents of a directory in an allowed folder
- web_search: search the web for information
- weather: get current weather for a location
- reminder: set a reminder for a future time
- file_write: write content to a file in allowed folders (needs approval)
- screen_read: capture and describe the screen content
- app_launch: launch an application (needs approval)

Only use tools when the user asks you to. Never run commands outside these tools.
All file access is restricted to configured folders.
"""

# Pending chats waiting for approval, keyed by approval_id
pending_chats: Dict[str, dict] = {}

# Local-only privacy mode (blocks cloud model and cloud voice calls)
local_only_mode = False


def get_setting(key: str) -> Optional[str]:
    conn = get_connection()
    try:
        row = conn.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
        return row["value"] if row else None
    finally:
        conn.close()


def set_setting(key: str, value: str) -> None:
    conn = get_connection()
    try:
        conn.execute(
            "INSERT INTO settings (key, value) VALUES (?, ?) "
            "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
            (key, value),
        )
        conn.commit()
    finally:
        conn.close()


def is_local_only() -> bool:
    global local_only_mode
    val = get_setting("local_only_mode")
    if val is not None:
        local_only_mode = val == "1"
    return local_only_mode


def set_local_only(enabled: bool) -> None:
    global local_only_mode
    local_only_mode = enabled
    set_setting("local_only_mode", "1" if enabled else "0")


def redact_secrets(text: str) -> str:
    """Redact potential secrets (API keys, tokens, passwords) from text."""
    patterns = [
        (r'(sk-[A-Za-z0-9]{20,})', 'sk-[REDACTED]'),
        (r'(sk-or-[A-Za-z0-9]{20,})', 'sk-or-[REDACTED]'),
        (r'(sk-proj-[A-Za-z0-9]{20,})', 'sk-proj-[REDACTED]'),
        (r'(ghp_[A-Za-z0-9]{20,})', 'ghp_[REDACTED]'),
        (r'(xoxb-[A-Za-z0-9-]{20,})', 'xoxb-[REDACTED]'),
        (r'(xoxc-[A-Za-z0-9-]{20,})', 'xoxc-[REDACTED]'),
        (r'(xoxp-[A-Za-z0-9-]{20,})', 'xoxp-[REDACTED]'),
        (r'(AIza[0-9A-Za-z\\-_]{35})', 'AIza[REDACTED]'),
        (r'(ya29\.[0-9A-Za-z\\-_]+)', 'ya29.[REDACTED]'),
        (r'(token\s*[:=]\s*["\']?[A-Za-z0-9\-_.]{20,})', 'token=[REDACTED]'),
        (r'(password\s*[:=]\s*["\']?[A-Za-z0-9\-_.]{8,})', 'password=[REDACTED]'),
        (r'(secret\s*[:=]\s*["\']?[A-Za-z0-9\-_.]{20,})', 'secret=[REDACTED]'),
    ]
    result = text
    for pattern, replacement in patterns:
        result = re.sub(pattern, replacement, result, flags=re.IGNORECASE)
    return result


# Local instant commands (no model needed)
LOCAL_COMMANDS = {
    "time": lambda: f"The time is {__import__('datetime').datetime.now().strftime('%I:%M %p')}",
    "date": lambda: f"Today is {__import__('datetime').datetime.now().strftime('%A, %B %d, %Y')}",
    "lock": lambda: _run_cmd("rundll32.exe user32.dll,LockWorkStation") or "Computer locked",
    "volume up": lambda: _run_cmd("powershell -c (New-Object -comObject WScript.Shell).SendKeys([char]175)") or "Volume up",
    "volume down": lambda: _run_cmd("powershell -c (New-Object -comObject WScript.Shell).SendKeys([char]174)") or "Volume down",
    "mute": lambda: _run_cmd("powershell -c (New-Object -comObject WScript.Shell).SendKeys([char]173)") or "Muted",
    "play pause": lambda: _run_cmd("powershell -c (New-Object -comObject WScript.Shell).SendKeys([char]179)") or "Play/pause",
    "next track": lambda: _run_cmd("powershell -c (New-Object -comObject WScript.Shell).SendKeys([char]176)") or "Next track",
    "previous track": lambda: _run_cmd("powershell -c (New-Object -comObject WScript.Shell).SendKeys([char]177)") or "Previous track",
}


def _run_cmd(cmd: str) -> bool:
    import subprocess
    try:
        subprocess.run(cmd, shell=True, capture_output=True, timeout=5)
        return True
    except Exception:
        return False


def handle_local_command(text: str) -> Optional[str]:
    """Check if text matches a local instant command. Returns response or None."""
    text_lower = text.lower().strip()
    for cmd, handler in LOCAL_COMMANDS.items():
        if cmd in text_lower:
            try:
                return handler()
            except Exception as exc:
                return f"Command '{cmd}' failed: {exc}"
    return None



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
        if is_local_only():
            follow_up = omniroute.chat(messages)
        else:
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
        if is_local_only():
            response = omniroute.chat(messages, tools=TOOL_SCHEMAS)
        else:
            response = ollama_client.chat(messages, tools=TOOL_SCHEMAS)
            if not response.get("message"):
                response = omniroute.chat(messages, tools=TOOL_SCHEMAS)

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


# Voice endpoints
@app.post("/voice/stt")
async def voice_stt(audio: UploadFile = File(...)) -> Dict[str, str]:
    """Speech-to-text: upload audio file, get transcribed text."""
    if is_local_only() and not stt.is_available():
        raise HTTPException(status_code=503, detail="STT not available in local-only mode")
    try:
        content = await audio.read()
        text = stt.transcribe_bytes(content)
        redacted = redact_secrets(text)
        return {"text": redacted, "raw": text}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"STT failed: {exc}")


@app.post("/voice/tts")
async def voice_tts(payload: Dict[str, str]) -> Dict[str, str]:
    """Text-to-speech: input text, get audio file path."""
    text = payload.get("text", "")
    if not text:
        raise HTTPException(status_code=400, detail="No text provided")
    redacted = redact_secrets(text)
    try:
        if tts.is_edge_available():
            path = await tts.speak_edge(redacted)
            return {"audio_path": path, "text": redacted, "engine": "edge"}
        elif tts.is_sapi_available():
            tts.speak_sapi(redacted)
            return {"audio_path": None, "text": redacted, "engine": "sapi"}
        else:
            raise HTTPException(status_code=503, detail="No TTS engine available")
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"TTS failed: {exc}")


@app.get("/voice/status")
def voice_status() -> Dict[str, Any]:
    """Check voice service availability."""
    return {
        "stt_available": stt.is_available(),
        "tts_edge_available": tts.is_edge_available(),
        "tts_sapi_available": tts.is_sapi_available(),
        "wakeword_available": wakeword.is_available(),
        "local_only": is_local_only(),
    }


@app.post("/voice/local-only")
def set_local_only_mode(payload: Dict[str, bool]) -> Dict[str, Any]:
    """Toggle local-only privacy mode."""
    enabled = payload.get("enabled", False)
    set_local_only(enabled)
    return {"local_only": is_local_only()}


@app.get("/voice/local-only")
def get_local_only_mode() -> Dict[str, Any]:
    """Get local-only privacy mode status."""
    return {"local_only": is_local_only()}


@app.post("/command/local")
def local_command(payload: Dict[str, str]) -> Dict[str, str]:
    """Execute a local instant command (no model needed)."""
    text = payload.get("text", "")
    if not text:
        raise HTTPException(status_code=400, detail="No command provided")
    response = handle_local_command(text)
    if response is None:
        raise HTTPException(status_code=400, detail="Not a recognized local command")
    return {"command": text, "response": response}


@app.get("/api/jobs/active")
def active_jobs() -> List[Dict[str, Any]]:
    """Return active jobs for SystemPulse polling."""
    conn = get_connection()
    try:
        rows = conn.execute(
            "SELECT id, agent, status, input, output, created_at, started_at, finished_at "
            "FROM jobs WHERE status IN ('pending', 'running') ORDER BY created_at DESC"
        ).fetchall()
        return [dict(row) for row in rows]
    finally:
        conn.close()


@app.get("/orb")
def orb_page() -> str:
    """Floating orb page - simple blue orb that can open the main window."""
    return """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>JARVIS Orb</title>
  <style>
    * { margin: 0; padding: 0; box-sizing: border-box; }
    html, body { width: 100%; height: 100%; background: transparent; overflow: hidden; display: flex; align-items: center; justify-content: center; font-family: 'Segoe UI', sans-serif; }
    .orb-container { position: relative; width: 100px; height: 100px; cursor: pointer; }
    .orb {
      width: 100%; height: 100%;
      background: radial-gradient(circle at 30% 30%, #5CC8FF, #1E90FF);
      border-radius: 50%;
      box-shadow: 0 0 30px rgba(30, 144, 255, 0.6), 0 0 60px rgba(30, 144, 255, 0.4);
      border: 2px solid #12406E;
      transition: all 0.3s ease;
      display: flex;
      align-items: center;
      justify-content: center;
      animation: pulse 2s ease-in-out infinite;
    }
    .orb:hover {
      transform: scale(1.1);
      box-shadow: 0 0 40px rgba(30, 144, 255, 0.8), 0 0 80px rgba(30, 144, 255, 0.6);
    }
    .orb:active { transform: scale(0.95); }
    .orb::after {
      content: 'J';
      color: #DCEEFF;
      font-weight: bold;
      font-size: 24px;
      filter: drop-shadow(0 0 2px rgba(0,0,0,0.5));
    }
    .hint {
      position: absolute;
      bottom: -25px;
      left: 50%;
      transform: translateX(-50%);
      font-size: 11px;
      color: #8FA6B8;
      white-space: nowrap;
      opacity: 0;
      transition: opacity 0.3s ease;
    }
    .orb-container:hover .hint { opacity: 1; }
    @keyframes pulse {
      0%, 100% { box-shadow: 0 0 30px rgba(30, 144, 255, 0.6), 0 0 60px rgba(30, 144, 255, 0.4); }
      50% { box-shadow: 0 0 40px rgba(30, 144, 255, 0.9), 0 0 80px rgba(30, 144, 255, 0.6); }
    }
  </style>
</head>
<body>
  <div class="orb-container" onclick="openMain()">
    <div class="orb"></div>
    <div class="hint">JARVIS</div>
  </div>
  <script>
    function openMain() {
      // Try to focus existing window, otherwise navigate to main
      window.location.href = '/';
    }
    // Keyboard shortcut: Ctrl+J to open main
    document.addEventListener('keydown', (e) => {
      if (e.ctrlKey && e.key === 'j') {
        openMain();
      }
    });
  </script>
</body>
</html>"""


# Serve built frontend (production desktop mode)
FRONTEND_DIST = Path(__file__).resolve().parent.parent / "dist"
if FRONTEND_DIST.exists():
    app.mount("/assets", StaticFiles(directory=str(FRONTEND_DIST / "assets")), name="assets")

    @app.get("/")
    async def spa_root():
        return FileResponse(str(FRONTEND_DIST / "index.html"))

    @app.get("/{full_path:path}")
    async def spa_fallback(full_path: str):
        if full_path.startswith(("api", "ws", "health", "pairing-code", "exchange-token", "voice", "command", "orb")):
            raise HTTPException(status_code=404)
        return FileResponse(str(FRONTEND_DIST / "index.html"))
