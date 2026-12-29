"""Additional tools: web_search, weather, reminders, files, screen_reading."""
import logging
import os
import subprocess
import webbrowser
from datetime import datetime
from typing import Any, Dict, Optional

import requests

from .base import Tool, register_tool

logger = logging.getLogger(__name__)


class WebSearchTool(Tool):
    name = "web_search"
    description = "Search the web for information."
    risk_level = "low"
    parameters = {
        "type": "object",
        "properties": {
            "query": {"type": "string", "description": "Search query"},
        },
        "required": ["query"],
        "additionalProperties": False,
    }

    def execute(self, args: Dict[str, Any]) -> Any:
        query = args["query"]
        try:
            # Use DuckDuckGo HTML search (no API key needed)
            resp = requests.get(
                "https://html.duckduckgo.com/html/",
                params={"q": query},
                headers={"User-Agent": "Mozilla/5.0"},
                timeout=10,
            )
            resp.raise_for_status()
            from bs4 import BeautifulSoup
            soup = BeautifulSoup(resp.text, "html.parser")
            results = []
            for result in soup.select(".result")[:5]:
                title = result.select_one(".result__title")
                snippet = result.select_one(".result__snippet")
                link = result.select_one(".result__a")
                results.append({
                    "title": title.get_text(strip=True) if title else "",
                    "snippet": snippet.get_text(strip=True) if snippet else "",
                    "url": link.get("href") if link else "",
                })
            return {"results": results, "query": query}
        except ImportError:
            # Fallback: just return search URL
            return {"results": [], "query": query, "note": "Install beautifulsoup4 for full search results"}
        except Exception as exc:
            logger.error(f"Web search failed: {exc}")
            return {"error": str(exc), "query": query}


class WeatherTool(Tool):
    name = "weather"
    description = "Get current weather for a location."
    risk_level = "low"
    parameters = {
        "type": "object",
        "properties": {
            "location": {"type": "string", "description": "City or location name"},
        },
        "required": ["location"],
        "additionalProperties": False,
    }

    def execute(self, args: Dict[str, Any]) -> Any:
        location = args["location"]
        try:
            # Use wttr.in (no API key needed)
            resp = requests.get(
                f"https://wttr.in/{location}",
                params={"format": "j1"},
                timeout=10,
            )
            resp.raise_for_status()
            data = resp.json()
            current = data.get("current_condition", [{}])[0]
            return {
                "location": location,
                "temperature": current.get("temp_C"),
                "temperature_f": current.get("temp_F"),
                "condition": current.get("weatherDesc", [{}])[0].get("value", ""),
                "humidity": current.get("humidity"),
                "wind_speed": current.get("windspeedKmph"),
            }
        except Exception as exc:
            logger.error(f"Weather failed: {exc}")
            return {"error": str(exc), "location": location}


class ReminderTool(Tool):
    name = "reminder"
    description = "Set a reminder for a future time."
    risk_level = "low"
    parameters = {
        "type": "object",
        "properties": {
            "message": {"type": "string", "description": "Reminder message"},
            "minutes": {"type": "integer", "description": "Minutes from now"},
        },
        "required": ["message", "minutes"],
        "additionalProperties": False,
    }

    def execute(self, args: Dict[str, Any]) -> Any:
        message = args["message"]
        minutes = args["minutes"]
        try:
            import threading
            import time

            def _remind():
                time.sleep(minutes * 60)
                # Try to notify via system
                try:
                    subprocess.run(
                        ["powershell", "-c",
                         f"Add-Type -AssemblyName System.Windows.Forms; "
                         f"[System.Windows.Forms.MessageBox]::Show('{message}', 'JARVIS Reminder')"],
                        capture_output=True,
                    )
                except Exception:
                    pass

            t = threading.Thread(target=_remind, daemon=True)
            t.start()

            return {
                "reminder_set": True,
                "message": message,
                "minutes": minutes,
                "fire_at": datetime.now().timestamp() + minutes * 60,
            }
        except Exception as exc:
            logger.error(f"Reminder failed: {exc}")
            return {"error": str(exc)}


class FileWriteTool(Tool):
    name = "file_write"
    description = "Write content to a file in allowed folders."
    risk_level = "high"
    parameters = {
        "type": "object",
        "properties": {
            "path": {"type": "string", "description": "File path to write"},
            "content": {"type": "string", "description": "Content to write"},
        },
        "required": ["path", "content"],
        "additionalProperties": False,
    }

    def execute(self, args: Dict[str, Any]) -> Any:
        path = args["path"]
        content = args["content"]
        if not self.is_path_allowed(path):
            return {"error": f"Path not allowed: {path}"}
        try:
            from pathlib import Path
            p = Path(path)
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(content, encoding="utf-8")
            return {"written": True, "path": path, "bytes": len(content)}
        except Exception as exc:
            logger.error(f"File write failed: {exc}")
            return {"error": str(exc), "path": path}


class ScreenReadTool(Tool):
    name = "screen_read"
    description = "Capture and describe the screen content."
    risk_level = "low"
    parameters = {
        "type": "object",
        "properties": {},
        "additionalProperties": False,
    }

    def execute(self, args: Dict[str, Any]) -> Any:
        try:
            import mss
            with mss.mss() as sct:
                screenshot = sct.grab(sct.monitors[0])
                from PIL import Image
                img = Image.frombytes("RGB", screenshot.size, screenshot.rgb)
                # Return basic info (actual OCR/vision would need a model)
                return {
                    "captured": True,
                    "size": [img.size[0], img.size[1]],
                    "mode": img.mode,
                    "note": "Screen captured. Use with vision model for content analysis.",
                }
        except ImportError:
            return {"error": "Install mss and Pillow for screen capture"}
        except Exception as exc:
            logger.error(f"Screen read failed: {exc}")
            return {"error": str(exc)}


class AppLaunchTool(Tool):
    name = "app_launch"
    description = "Launch an application."
    risk_level = "medium"
    parameters = {
        "type": "object",
        "properties": {
            "app_name": {"type": "string", "description": "Name of application to launch"},
        },
        "required": ["app_name"],
        "additionalProperties": False,
    }

    def execute(self, args: Dict[str, Any]) -> Any:
        app_name = args["app_name"]
        try:
            subprocess.Popen([app_name], shell=True)
            return {"launched": True, "app": app_name}
        except Exception as exc:
            logger.error(f"App launch failed: {exc}")
            return {"error": str(exc), "app": app_name}


register_tool(WebSearchTool())
register_tool(WeatherTool())
register_tool(ReminderTool())
register_tool(FileWriteTool())
register_tool(ScreenReadTool())
register_tool(AppLaunchTool())
