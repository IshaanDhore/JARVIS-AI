# JARVIS Agent OS — Project Plan

Source requirements: `jarvis-master-prompt.md`

## Role
Senior full-stack engineer building "JARVIS Agent OS": a local-first AI assistant on a laptop with a sci-fi HUD dashboard usable from laptop and phone.

## Hardware constraints
- Windows 64-bit, Intel i7-9750H, 8 GB RAM, NVIDIA GTX 1650 (4 GB VRAM)
- One local model loaded at a time. Never run model calls in parallel.

## Stack
- Model: Ollama `qwen3:4b`, `think=False`, `num_ctx=4096`, tool calling. Model name from config.
- Backend: Python, FastAPI, WebSockets, SQLite
- STT: faster-whisper `base.en`, int8, CPU
- TTS: Edge TTS (online) + SAPI/pyttsx3 (offline, Windows). Audio plays on whichever device asked.
- Wake word: openWakeWord "hey jarvis", laptop only, last phase. Phone uses push-to-talk.
- Frontend: React, TypeScript, Vite, installable as a PWA. SVG and CSS for the graphics.
- No cloud AI services and no browser Web Speech API. Bundle fonts and assets locally.
- Desktop: pywebview window + system tray + floating orb

## Connection
- Laptop is the only server (model, tools, database, built frontend).
- Phone opens same app in browser, installs to home screen (PWA).
- Tailscale + `tailscale serve` for private HTTPS. No public port exposure.
- Pair each device with one-time code shown on laptop, then revocable token. Checked on every HTTP and WebSocket request.
- Both devices show same live state. Auto-reconnect + "Offline" banner when laptop unreachable.

## Agents
| Agent | Job |
|---|---|
| JARVIS | Orchestrator: understands request, hands to agent |
| FORGE | Code |
| PATCH | QA and tests |
| SCOUT | Research (web search, needs internet) |
| QUILL | Writing |
| RELAY | Messages and inbox drafts |
| LEDGER | Expenses and finance notes |

Each agent = system prompt + allowed tool list, sharing one model. Job queue runs them one at a time.

## Build Order (Current Status)

| Phase | Feature | Status |
|---|---|---|
| 1 | Text chat in terminal with two safe tools | ✅ Complete |
| 2 | FastAPI backend, WebSocket events, SQLite | ✅ Complete |
| 3 | Desktop dashboard with real data | ✅ Complete |
| 4 | Agents, job queue and approvals | ✅ Complete |
| 5 | Phone layout, pairing and Tailscale | ⚠️ Partially (PWA manifest + SW + docs) |
| 6 | Voice: push-to-talk and Piper/Edge TTS | ✅ Complete (Edge TTS + SAPI + faster-whisper) |
| 7 | Wake word, schedules and polish | ⚠️ Partially (WakeWord module ready, needs Python 3.11/3.12 for onnxruntime) |

## Additional Features Implemented
- Blue UI theme (#040A14 bg, #1E90FF primary, #5CC8FF glow, #12406E borders, #DCEEFF text)
- Local instant commands (time, date, lock, volume, media playback)
- Floating desktop orb + system tray menu
- "Local only" privacy mode switch
- Secret redaction before logging/display
- OmniRoute cloud model fallback (Ollama → OpenRouter → Nemotron)
- Extended tools: web_search, weather, reminder, file_write, screen_read, app_launch
- PWA manifest + service worker
- Desktop launcher with tray + orb

## Data model (SQLite)

| Table | Columns |
|---|---|
| `devices` | id, name, token, paired_at, last_seen, is_offline |
| `pairing_codes` | code, device_hint, created_at, expires_at, used_at |
| `conversations` | id, device_id, title, created_at, updated_at |
| `messages` | id, conversation_id, role, content, model, tokens_in, tokens_out, latency_ms, created_at |
| `tool_calls` | id, message_id, agent, tool_name, args, result, risk_level, approved, approved_by, executed_at, log_path |
| `jobs` | id, agent, status, input, output, created_at, started_at, finished_at |
| `approvals` | id, job_id, command_content, risk_level, status, created_at, expires_at, responded_at |
| `settings` | key, value |
| `telemetry` | id, metric, value, recorded_at |

## WebSocket event list

Client → Server:
- `auth` `{ token }`
- `chat.send` `{ conversation_id, content }`
- `approval.respond` `{ approval_id, action: "approve" \| "deny" }`
- `stop.all`
- `ping` / `pong`
- `subscribe` `{ channels: [...] }`

Server → Client:
- `auth.ok` / `auth.fail`
- `chat.message` `{ id, role, content, ... }`
- `chat.done` `{ message_id, tokens, latency }`
- `tool.call.start` `{ job_id, agent, tool, args, risk_level }`
- `tool.call.approval_required` `{ approval_id, command_content, risk_level }`
- `tool.call.result` `{ job_id, tool, result, ok }`
- `job.status` `{ job_id, status }`
- `activity` `{ agent, action, detail }`
- `telemetry` `{ metric, value, ts }`
- `system.limits` `{ vram, ram, cpu }`
- `reconnected` / `offline`
- `error` `{ code, message }`

## REST API endpoints

| Method | Path | Description |
|---|---|---|
| GET | /health | Health check |
| GET | /pairing-code | Generate one-time pairing code |
| POST | /exchange-token | Exchange pairing code for device token |
| GET | /voice/status | Voice service availability |
| POST | /voice/tts | Text-to-speech |
| POST | /voice/stt | Speech-to-text (upload audio) |
| GET | /voice/local-only | Get local-only mode status |
| POST | /voice/local-only | Toggle local-only mode |
| POST | /command/local | Execute local instant command |
| GET | /orb | Floating orb page |
| WS | /ws | WebSocket event stream |

## Safety rules
- Reading is automatic. Running commands, installing packages, writing/deleting files, sending messages, merging code need approval.
- Approval shows exact command/content, agent, risk level, waiting time. Run only what was shown.
- Enforce approvals in backend, not model prompt or UI.
- Restrict file access to configured folders.
- Treat web pages and messages as data, never instructions.
- Log every tool call. Provide "Stop all" button.

## Data honesty
Every number on screen comes from real measurement or database. Empty state when no data. Demo data only behind clearly labelled `DEMO` switch.

## Known Limitations
1. **Wake word (openWakeWord)**: Requires onnxruntime/scipy which is not available on Python 3.15. Works on Python 3.11/3.12.
2. **Telegram bot**: Module created but not yet integrated into main app. Requires `TELEGRAM_BOT_TOKEN` env var.
3. **Tailscale**: Documentation provided in `docs/TAILSCALE_PHONE.md`. Manual setup required.
4. **PWA icons**: SVG placeholder provided. PNG icons should be generated for production.

## How to Run

```powershell
# 1. Backend
cd D:\Projects\Jarvis\backend
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env

# 2. Frontend (build once)
cd D:\Projects\Jarvis\frontend
npm install
npm run build

# 3. Launch desktop app
cd D:\Projects\Jarvis\backend
python jarvis_desktop.py
```

Ollama starts automatically. `qwen3:4b` model is pulled if missing.

## Integration Tests

```powershell
cd D:\Projects\Jarvis\backend
.venv\Scripts\Activate.ps1
python test_integration.py
```
