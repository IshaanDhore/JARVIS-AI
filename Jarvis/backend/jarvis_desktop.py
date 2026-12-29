"""JARVIS Agent OS - Windows desktop launcher (pywebview + system tray)."""
import os
import sys
import time
import subprocess
import threading
import urllib.request
import urllib.error
import webbrowser
import threading as _threading

import uvicorn
import webview
from PIL import Image
import pystray

BACKEND_DIR = os.path.dirname(os.path.abspath(__file__))
OLLAMA_MODEL = "qwen3:4b"
OLLAMA_HOST = "http://127.0.0.1:11434"

# Global references
main_window = None
orb_window = None
tray_icon = None
ollama_proc = None
server_thread = None


def create_tray_image() -> Image.Image:
    """Create a simple blue orb icon for the system tray."""
    size = 64
    image = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    from PIL import ImageDraw
    draw = ImageDraw.Draw(image)
    # Blue orb
    draw.ellipse([4, 4, size - 4, size - 4], fill=(30, 144, 255, 255))
    # Glow ring
    draw.ellipse([2, 2, size - 2, size - 2], outline=(92, 200, 255, 180), width=2)
    # Center dot
    draw.ellipse([24, 24, 40, 40], fill=(220, 238, 255, 255))
    return image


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


def show_main_window(icon=None, item=None):
    global main_window
    if main_window:
        try:
            main_window.show()
            main_window.focus()
        except Exception:
            pass


def hide_main_window(icon=None, item=None):
    global main_window
    if main_window:
        try:
            main_window.hide()
        except Exception:
            pass


def toggle_orb(icon=None, item=None):
    global orb_window
    if orb_window:
        try:
            orb_window.destroy()
            orb_window = None
        except Exception:
            pass
    else:
        try:
            orb_window = webview.create_window(
                "JARVIS Orb",
                "http://127.0.0.1:8000/orb",
                width=120,
                height=120,
                frameless=True,
                resizable=False,
                always_on_top=True,
                text_select=False,
            )
            # Position orb at bottom-right
            import screeninfo
            try:
                monitors = screeninfo.get_monitors()
                m = monitors[0]
                x = m.width - 160
                y = m.height - 180
                orb_window.move(x, y)
            except Exception:
                pass
            webview.start(debug=False, func=None)  # non-blocking for orb
        except Exception as exc:
            print(f"Orb window failed: {exc}")


def exit_app(icon=None, item=None):
    global tray_icon, main_window, orb_window, ollama_proc
    try:
        if tray_icon:
            tray_icon.stop()
    except Exception:
        pass
    try:
        if orb_window:
            orb_window.destroy()
    except Exception:
        pass
    try:
        if main_window:
            main_window.destroy()
    except Exception:
        pass
    if ollama_proc:
        ollama_proc.terminate()
    os._exit(0)


def run_tray():
    global tray_icon
    image = create_tray_image()
    menu = pystray.Menu(
        pystray.MenuItem("Show JARVIS", show_main_window),
        pystray.MenuItem("Hide JARVIS", hide_main_window),
        pystray.MenuItem("Toggle Orb", toggle_orb),
        pystray.MenuItem("Exit", exit_app),
    )
    tray_icon = pystray.Icon("JARVIS", image, "JARVIS Agent OS", menu)
    tray_icon.run()


def main():
    global ollama_proc, server_thread, main_window

    # 1. Start Ollama if needed
    ollama_proc = start_ollama_serve()
    if ollama_proc:
        print("Starting Ollama...")
        if not wait_for_ollama(60):
            print("ERROR: Ollama failed to start.")
            if ollama_proc:
                ollama_proc.terminate()
            return

    # 2. Ensure model is available
    print(f"Ensuring model {OLLAMA_MODEL} is available...")
    ensure_model()

    # 3. Start FastAPI backend
    server_thread = threading.Thread(target=start_server, daemon=True)
    server_thread.start()

    # 4. Start system tray in background thread
    tray_thread = _threading.Thread(target=run_tray, daemon=True)
    tray_thread.start()

    # Give the server a moment to start
    time.sleep(2)

    print("Opening JARVIS Agent OS at http://127.0.0.1:8000")
    webbrowser.open("http://127.0.0.1:8000")

    # 5. Open main desktop window
    try:
        main_window = webview.create_window(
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

    # Cleanup on exit
    if ollama_proc:
        ollama_proc.terminate()


if __name__ == "__main__":
    main()
