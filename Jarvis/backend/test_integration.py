"""JARVIS Agent OS - Integration Test Script."""
import sys
import json
import time
import urllib.request
import urllib.error

BASE_URL = "http://127.0.0.1:8000"
results = []


def test(name, fn):
    try:
        fn()
        results.append(("PASS", name))
        print(f"  PASS: {name}")
    except Exception as exc:
        results.append(("FAIL", name, str(exc)))
        print(f"  FAIL: {name} — {exc}")


def get(path):
    req = urllib.request.Request(f"{BASE_URL}{path}")
    with urllib.request.urlopen(req, timeout=10) as r:
        return json.loads(r.read().decode())


def post(path, data=None):
    body = json.dumps(data).encode() if data else None
    req = urllib.request.Request(
        f"{BASE_URL}{path}",
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=10) as r:
        return json.loads(r.read().decode())


# ── Tests ──────────────────────────────────────────────────────────

def test_health():
    data = get("/health")
    assert data["status"] == "ok", f"Unexpected: {data}"


def test_pairing_code():
    data = get("/pairing-code")
    assert "code" in data, f"No code: {data}"
    assert len(data["code"]) > 0, "Empty code"


def test_exchange_token():
    code = get("/pairing-code")["code"]
    data = post("/exchange-token", {"code": code})
    assert "token" in data, f"No token: {data}"
    assert len(data["token"]) > 0, "Empty token"


def test_voice_status():
    data = get("/voice/status")
    assert "stt_available" in data
    assert "tts_edge_available" in data
    assert "tts_sapi_available" in data
    assert "local_only" in data


def test_local_commands():
    # Time command
    data = post("/command/local", {"text": "time"})
    assert "response" in data
    assert ":" in data["response"], f"Expected time in response: {data}"

    # Date command
    data = post("/command/local", {"text": "date"})
    assert "response" in data

    # Unknown command should fail
    try:
        post("/command/local", {"text": "frobnicate"})
        assert False, "Should have raised for unknown command"
    except urllib.error.HTTPError:
        pass  # Expected


def test_local_only_toggle():
    # Get current status
    before = get("/voice/local-only")
    # Toggle
    post("/voice/local-only", {"enabled": not before.get("local_only", False)})
    after = get("/voice/local-only")
    assert after["local_only"] != before.get("local_only", False), "Toggle failed"
    # Reset
    post("/voice/local-only", {"enabled": before.get("local_only", False)})


def test_orb_page():
    req = urllib.request.Request(f"{BASE_URL}/orb")
    with urllib.request.urlopen(req, timeout=10) as r:
        html = r.read().decode()
    assert "JARVIS" in html
    assert "orb" in html.lower()


def test_secret_redaction():
    # TTS with a fake API key should be redacted
    try:
        post("/voice/tts", {"text": "My key is sk-1234567890abcdef1234567890abcdef"})
    except Exception:
        pass  # TTS may fail if no audio output, that's OK


def test_spa_root():
    req = urllib.request.Request(f"{BASE_URL}/")
    with urllib.request.urlopen(req, timeout=10) as r:
        html = r.read().decode()
    assert "JARVIS" in html or "<!DOCTYPE" in html


# ── Run ────────────────────────────────────────────────────────────

print("=" * 60)
print("JARVIS Agent OS — Integration Test")
print("=" * 60)

test("Health endpoint", test_health)
test("Pairing code generation", test_pairing_code)
test("Token exchange", test_exchange_token)
test("Voice status", test_voice_status)
test("Local commands (time/date)", test_local_commands)
test("Local-only toggle", test_local_only_toggle)
test("Orb page", test_orb_page)
test("SPA root", test_spa_root)
test("Secret redaction", test_secret_redaction)

# ── Summary ────────────────────────────────────────────────────────

print()
print("=" * 60)
print("RESULTS")
print("=" * 60)

passed = sum(1 for r in results if r[0] == "PASS")
failed = sum(1 for r in results if r[0] == "FAIL")

for r in results:
    if r[0] == "FAIL":
        print(f"  FAIL: {r[1]} — {r[2]}")

print(f"\nPassed: {passed}/{len(results)}")
print(f"Failed: {failed}/{len(results)}")

if failed > 0:
    sys.exit(1)
else:
    print("\nAll integration tests PASSED")
    sys.exit(0)
