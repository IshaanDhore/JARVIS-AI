"""Terminal chat client for JARVIS Agent OS Phase 1."""
import asyncio
import json
import urllib.request

import websockets


WS_URL = "ws://localhost:8000/ws"
API_URL = "http://localhost:8000"


def get_token() -> str:
    """Fetch a pairing code, exchange it for a device token, and return it."""
    code = None
    try:
        with urllib.request.urlopen(API_URL + "/pairing-code", timeout=5) as r:
            data = json.loads(r.read().decode())
            code = data.get("code", "")
    except Exception:
        pass

    if not code:
        print("Could not reach backend to get a pairing code.")
        return input("Paste your device token manually: ").strip()

    print(f"Pairing code: {code}")

    # Exchange the code for a token
    try:
        req = urllib.request.Request(
            API_URL + "/exchange-token",
            data=json.dumps({"code": code}).encode(),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=5) as r:
            data = json.loads(r.read().decode())
            token = data.get("token", "")
    except Exception as exc:
        print(f"Failed to exchange pairing code: {exc}")
        return input("Paste your device token manually: ").strip()

    if not token:
        print("No token returned from exchange.")
        return input("Paste your device token manually: ").strip()

    print("Token obtained.\n")
    return token


async def main() -> None:
    print("=== JARVIS Agent OS - Terminal Chat (Phase 1) ===")
    print("Connecting to", WS_URL)

    token = get_token()

    async with websockets.connect(WS_URL) as ws:
        # Authenticate
        await ws.send(json.dumps({"type": "auth", "token": token}))

        try:
            raw = await asyncio.wait_for(ws.recv(), timeout=10)
            msg = json.loads(raw)
            if msg.get("type") != "auth.ok":
                print(f"Authentication failed: {msg}")
                return
            print("[auth] authenticated\n")
        except asyncio.TimeoutError:
            print("Authentication timed out.")
            return

        print("Type messages to chat. Type 'quit' to exit.\n")

        while True:
            try:
                user_input = input("You: ").strip()
            except (EOFError, KeyboardInterrupt):
                print("\nGoodbye.")
                break

            if not user_input:
                continue
            if user_input.lower() in ("quit", "exit"):
                print("Goodbye.")
                break

            await ws.send(json.dumps({"type": "chat.send", "conversation_id": 0, "content": user_input}))

            while True:
                try:
                    raw = await asyncio.wait_for(ws.recv(), timeout=60)
                except asyncio.TimeoutError:
                    print("Server timed out.")
                    break

                msg = json.loads(raw)
                mtype = msg.get("type")

                if mtype == "auth.ok":
                    print("[auth] authenticated")
                elif mtype == "auth.fail":
                    print(f"[auth] failed: {msg.get('message')}")
                    break
                elif mtype == "chat.message":
                    role = msg.get("role", "assistant")
                    content = msg.get("content", "")
                    print(f"\nJARVIS: {content}\n")
                elif mtype == "chat.done":
                    print(f"[done tokens={msg.get('tokens')} latency_ms={msg.get('latency_ms')}]")
                    break
                elif mtype == "tool.call.approval_required":
                    aid = msg.get("approval_id")
                    tool = msg.get("tool")
                    args = msg.get("args")
                    risk = msg.get("risk_level")
                    print(f"\n[APPROVAL REQUIRED] id={aid} tool={tool} risk={risk} args={args}")
                    ans = input("Approve? (y/n): ").strip().lower()
                    action = "approve" if ans == "y" else "deny"
                    await ws.send(json.dumps({"type": "approval.respond", "approval_id": aid, "action": action}))
                elif mtype == "approval.responded":
                    print(f"[approval] {msg.get('status')}")
                elif mtype == "error":
                    print(f"[error] {msg.get('code')}: {msg.get('message')}")
                elif mtype == "pong":
                    pass
                else:
                    print(f"[{mtype}] {msg}")


if __name__ == "__main__":
    asyncio.run(main())
