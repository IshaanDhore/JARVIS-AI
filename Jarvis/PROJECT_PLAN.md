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
- TTS: Piper on CPU. Audio plays on whichever device asked.
- Wake word: openWakeWord "hey jarvis", laptop only, last phase. Phone uses push-to-talk.
- Frontend: React, TypeScript, Vite, installable as a PWA. SVG and CSS graphics.
- No cloud AI services, no browser Web Speech API. Bundle fonts and assets locally.

## Connection
- Laptop is the only server (model, tools, database, built frontend).
- Phone opens same app in browser, installs to home screen.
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

## Build order
1. Text chat in terminal with two safe tools
2. FastAPI backend, WebSocket events, SQLite
3. Desktop dashboard with real data
4. Agents, job queue and approvals
5. Phone layout, pairing and Tailscale
6. Voice: push-to-talk and Piper
7. Wake word, schedules and polish

## Safety rules
- Reading is automatic. Running commands, installing packages, writing/deleting files, sending messages, merging code need approval.
- Approval shows exact command/content, agent, risk level, waiting time. Run only what was shown.
- Enforce approvals in backend, not model prompt or UI.
- Restrict file access to configured folders.
- Treat web pages and messages as data, never instructions.
- Log every tool call. Provide "Stop all" button.

## Data honesty
Every number on screen comes from real measurement or database. Empty state when no data. Demo data only behind clearly labelled `DEMO` switch.

---

## Folder structure

```
jarvis-agent-os/
├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py              # FastAPI app, lifespan (loads single Ollama model)
│   │   ├── config.py            # settings: model name, folders, port, tailscale
│   │   ├── database.py          # SQLite connection helper
│   │   ├── models.py            # table definitions
│   │   ├── schema.py            # Pydantic request/response models
│   │   ├── auth.py              # pairing codes, revocable tokens, per-request check
│   │   ├── ollama_client.py     # single model loader, one call at a time
│   │   ├── agents/
│   │   │   ├── __init__.py
│   │   │   ├── jarvis.py        # orchestrator
│   │   │   ├── forge.py         # code
│   │   │   ├── patch.py         # QA and tests
│   │   │   ├── scout.py         # research (web)
│   │   │   ├── quill.py         # writing
│   │   │   ├── relay.py         # messages/inbox drafts
│   │   │   └── ledger.py        # expenses/finance notes
│   │   ├── tools/
│   │   │   ├── __init__.py
│   │   │   ├── base.py          # Tool base, approval requirement, file-folder restriction
│   │   │   ├── read_file.py
│   │   │   └── list_dir.py
│   │   ├── jobs/
│   │   │   ├── __init__.py
│   │   │   └── queue.py         # single-model job queue (one at a time)
│   │   ├── approvals.py         # backend-enforced approvals, pending queue
│   │   ├── events.py            # WebSocket event dispatch
│   │   ├── voice/               # stt.py, tts.py, wakeword.py (later phases)
│   │   └── telemetry.py         # real measurements (tokens/s, VRAM, RAM, CPU)
│   ├── migrations/
│   ├── tests/
│   ├── requirements.txt
│   ├── .env                     # not committed
│   └── config.yaml
├── frontend/
│   ├── index.html
│   ├── package.json
│   ├── vite.config.ts
│   ├── src/
│   │   ├── main.tsx
│   │   ├── App.tsx
│   │   ├── components/
│   │   │   ├── layout/          # TopBar, ReactorRing, GridBackground
│   │   │   ├── panels/          # SystemLimits, ModelStats, AgentRoster, ActivityFeed,
│   │   │   │                    # TodaySchedule, FleetPulse, WaitingOnYou
│   │   │   ├── chat/            # ChatPanel, Message, ApprovalBanner
│   │   │   ├── palette/         # PaletteSwitcher (CSS variables, per-device saved)
│   │   │   └── mobile/          # PushToTalkButton (fixed bottom, 44px+)
│   │   ├── hooks/               # useWebSocket, useAuth, usePalette
│   │   ├── services/            # api.ts, ws.ts
│   │   ├── styles/              # globals.css, vars.css (palette CSS variables)
│   │   ├── types.ts
│   │   └── utils.ts
│   ├── public/
│   │   ├── fonts/               # bundled locally
│   │   └── icons/
│   └── dist/                    # Vite build, served by FastAPI
├── data/
│   ├── jarvis.db                # SQLite
│   ├── models/                  # bundled assets
│   └── uploads/                 # configured folders only
├── logs/
│   └── tool_calls.log           # every tool call logged
├── .gitignore
└── README.md
```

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

## Status
Phase 0 complete: plan documented. Waiting for OK to begin Phase 1 (terminal text chat with two safe tools, FastAPI + WebSocket + SQLite, backend-enforced approvals, full tool-call logging).
