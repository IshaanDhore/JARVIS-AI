# JARVIS Agent OS — Phone Access via Tailscale

## Overview

The phone opens the same JARVIS app in its browser and installs it to the home screen (PWA). The laptop is the only server. All phone traffic goes through Tailscale for private HTTPS — no public port exposure.

## Prerequisites

1. Install Tailscale on the laptop: https://tailscale.com/download
2. Install Tailscale on the phone: iOS App Store or Android Play Store
3. Join both devices to the same Tailscale network (tailnet)

## Step 1: Authenticate Tailscale on Laptop

```powershell
# Run once on the laptop
tailscale up
```

This will open a browser to authenticate. After signing in, note your Tailscale IP (e.g., `100.x.y.z`):

```powershell
tailscale status
```

## Step 2: Enable Tailscale Serve for HTTPS

```powershell
# Serve the JARVIS backend over HTTPS via Tailscale
tailscale serve --https=8000 --http=off
```

This makes `https://<your-tailscale-ip>` available privately on your tailnet.

## Step 3: Pair Phone with JARVIS

1. Open the JARVIS app on the laptop
2. Click "Pair Device" or visit `http://127.0.0.1:8000/pairing-code` to get a one-time code
3. On the phone, open `https://<tailscale-ip>/` in the browser
4. Enter the pairing code when prompted
5. The phone receives a revocable token
6. Install the PWA to the home screen (browser menu → "Add to Home Screen")

## Step 4: Phone Usage

- The phone uses push-to-talk (no wake word)
- Both devices show the same live state via WebSocket
- Auto-reconnect when the laptop is unreachable
- "Offline" banner shows when connection is lost

## Security

- Pairing codes are single-use and expire after 10 minutes
- Tokens are checked on every HTTP and WebSocket request
- Tokens are revocable from the laptop dashboard
- Never expose port 8000 to the public internet — use Tailscale only

## Troubleshooting

| Problem | Solution |
|---------|----------|
| Phone can't reach laptop | Check both devices are on same Tailscale tailnet |
| HTTPS cert warning | Use `https://<tailscale-ip>` not `http://` |
| Pairing code expired | Generate a new code from the laptop |
| Microphone not working on phone | Use HTTPS (required for microphone access) |
| Offline banner stays | Check laptop is running and on Tailscale |
