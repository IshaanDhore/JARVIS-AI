"""JARVIS Agent OS - Windows desktop launcher (pywebview)."""
import os
import sys
import time
import subprocess
import threading
import urllib.request
import urllib.error
import webbrowser

import uvicorn
import webview

BACKEND_DIR = os.path.dirname(os.path.abspath(__file__))
OLLAMA_MODEL = "qwen3:4b"
OLLAMA_HOST = "http://127.0.0.1:11434"


def ollama_running() -> bool:
    try:
        urllib.request.urlopen(OLLAMA_HOST + "/api/tags", timeout=2)
        return True
    except Exception:
        return False


def start_ollama_serve() -> subprocess.Popen | None:
    if ollama_running():
        return None
    try:
        proc = subprocess.Popen(
            ["ollama", "serve"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
        )
        return proc
    except FileNotFoundError:
        print("ERROR: Ollama not found. Install from https://ollama.com")
        return None


def wait_for_ollama(timeout: int = 60) -> bool:
    start = time.time()
    while time.time() - start < timeout:
        if ollama_running():
            return True
        time.sleep(1)
    return False


def ensure_model() -> None:
    try:
        with urllib.request.urlopen(OLLAMA_HOST + "/api/tags", timeout=5) as r:
            import json

            tags = json.loads(r.read().decode())
            models = [m.get("name", "") for m in tags.get("models", [])]
            if any(OLLAMA_MODEL in m for m in models):
                print(f"Model {OLLAMA_MODEL} already present.")
                return
    except Exception:
        pass
    print(f"Pulling model {OLLAMA_MODEL}...")
    try:
        req = urllib.request.Request(
            OLLAMA_HOST + "/api/pull",
            data=json.dumps({"name": OLLAMA_MODEL}).encode(),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=300) as r:
            for line in r:
                pass
    except Exception as exc:
        print(f"WARNING: Could not pull model {OLLAMA_MODEL}: {exc}")


def start_server():
    uvicorn.run("app.main:app", host="127.0.0.1", port=8000, reload=False, log_level="info")


def main():
    ollama_proc = start_ollama_serve()
    if ollama_proc:
        print("Starting Ollama...")
        if not wait_for_ollama(60):
            print("ERROR: Ollama failed to start.")
            if ollama_proc:
                ollama_proc.terminate()
            return

    print(f"Ensuring model {OLLAMA_MODEL} is available...")
    ensure_model()

    server_thread = threading.Thread(target=start_server, daemon=True)
    server_thread.start()

    # Give the server a moment to start
    time.sleep(2)

    # Open browser fallback first so user can see something immediately
    print("Opening JARVIS Agent OS at http://127.0.0.1:8000")
    webbrowser.open("http://127.0.0.1:8000")

    # Try to open desktop window
    try:
        window = webview.create_window(
            "JARVIS Agent OS",
            "http://127.0.0.1:8000",
            width=1200,
            height=800,
            resizable=True,
            minimized=False,
            fullscreen=False,
            text_select=False,
        )
        webview.start(debug=False)
    except Exception as exc:
        print(f"Desktop window failed to open: {exc}")
        print("The app is still running at http://127.0.0.1:8000")
        print("Press Ctrl+C to stop the server.")

    if ollama_proc:
        ollama_proc.terminate()


if __name__ == "__main__":
    main()
