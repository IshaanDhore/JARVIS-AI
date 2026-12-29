"""OmniRoute cloud model fallback with Ollama local fallback."""
import logging
import os
from typing import Optional, Dict, Any, List

import requests

logger = logging.getLogger(__name__)


class OmniRoute:
    """Routes model calls: Ollama (local) first, then cloud fallbacks (Nemotron, OpenRouter)."""

    def __init__(self, ollama_host: str = "http://127.0.0.1:11434",
                 local_model: str = "qwen3.5:2b",
                 openrouter_api_key: Optional[str] = None,
                 nemotron_api_key: Optional[str] = None,
                 local_only: bool = False) -> None:
        self.ollama_host = ollama_host
        self.local_model = local_model
        self.openrouter_api_key = openrouter_api_key or os.getenv("OPENROUTER_API_KEY", "")
        self.nemotron_api_key = nemotron_api_key or os.getenv("NEMOTRON_API_KEY", "")
        self.local_only = local_only

    def is_local_only(self) -> bool:
        return self.local_only

    def set_local_only(self, enabled: bool) -> None:
        self.local_only = enabled

    def chat(self, messages: List[Dict[str, str]],
             model: Optional[str] = None,
             think: bool = False,
             num_ctx: int = 4096,
             tools: Optional[List[Dict[str, Any]]] = None) -> Dict[str, Any]:
        """Chat with fallback: local Ollama -> OpenRouter -> Nemotron."""
        model = model or self.local_model

        # Try local Ollama first
        try:
            result = self._ollama_chat(messages, model, think, num_ctx, tools)
            if result.get("ok"):
                return result
        except Exception as exc:
            logger.warning(f"Ollama chat failed: {exc}")

        # If local-only mode, don't try cloud
        if self.local_only:
            return {"ok": False, "error": "Local-only mode: cloud models disabled", "message": ""}

        # Try OpenRouter
        if self.openrouter_api_key:
            try:
                result = self._openrouter_chat(messages, model, think, num_ctx, tools)
                if result.get("ok"):
                    return result
            except Exception as exc:
                logger.warning(f"OpenRouter chat failed: {exc}")

        # Try NVIDIA Nemotron
        if self.nemotron_api_key:
            try:
                result = self._nemotron_chat(messages, model, think, num_ctx, tools)
                if result.get("ok"):
                    return result
            except Exception as exc:
                logger.warning(f"Nemotron chat failed: {exc}")

        return {"ok": False, "error": "All model providers failed", "message": ""}

    def _ollama_chat(self, messages: List[Dict[str, str]],
                     model: str, think: bool, num_ctx: int,
                     tools: Optional[List[Dict[str, Any]]]) -> Dict[str, Any]:
        import ollama
        client = ollama.Client(host=self.ollama_host)
        options = {"num_ctx": num_ctx}
        response = client.chat(
            model=model,
            messages=messages,
            tools=tools,
            think=think,
            options=options,
        )
        message = response.get("message", {})
        return {
            "ok": True,
            "message": message,
            "content": message.get("content", ""),
            "tool_calls": message.get("tool_calls"),
            "latency_ms": response.get("latency_ms", 0),
            "eval_count": response.get("eval_count", 0),
            "provider": "ollama",
            "model": model,
        }

    def _openrouter_chat(self, messages: List[Dict[str, str]],
                         model: str, think: bool, num_ctx: int,
                         tools: Optional[List[Dict[str, Any]]]) -> Dict[str, Any]:
        headers = {
            "Authorization": f"Bearer {self.openrouter_api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": model,
            "messages": messages,
            "max_tokens": num_ctx,
            "temperature": 0.7,
        }
        if tools:
            payload["tools"] = tools

        resp = requests.post(
            "https://openrouter.ai/api/v1/chat/completions",
            headers=headers,
            json=payload,
            timeout=30,
        )
        resp.raise_for_status()
        data = resp.json()
        choice = data.get("choices", [{}])[0]
        msg = choice.get("message", {})

        return {
            "ok": True,
            "message": msg,
            "content": msg.get("content", ""),
            "tool_calls": msg.get("tool_calls"),
            "latency_ms": 0,
            "eval_count": data.get("usage", {}).get("completion_tokens", 0),
            "provider": "openrouter",
            "model": model,
        }

    def _nemotron_chat(self, messages: List[Dict[str, str]],
                       model: str, think: bool, num_ctx: int,
                       tools: Optional[List[Dict[str, Any]]]) -> Dict[str, Any]:
        headers = {
            "Authorization": f"Bearer {self.nemotron_api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": model,
            "messages": messages,
            "max_tokens": num_ctx,
            "temperature": 0.7,
        }
        if tools:
            payload["tools"] = tools

        resp = requests.post(
            "https://integrate.api.nvidia.com/v1/chat/completions",
            headers=headers,
            json=payload,
            timeout=30,
        )
        resp.raise_for_status()
        data = resp.json()
        choice = data.get("choices", [{}])[0]
        msg = choice.get("message", {})

        return {
            "ok": True,
            "message": msg,
            "content": msg.get("content", ""),
            "tool_calls": msg.get("tool_calls"),
            "latency_ms": 0,
            "eval_count": data.get("usage", {}).get("completion_tokens", 0),
            "provider": "nemotron",
            "model": model,
        }
