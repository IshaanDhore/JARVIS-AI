import threading
import time
from typing import Any, Dict, List, Optional

import ollama

from .config import MODEL_NAME, MODEL_NUM_CTX, MODEL_THINK, OLLAMA_HOST


class OllamaClient:
    def __init__(self) -> None:
        self._client = ollama.Client(host=OLLAMA_HOST)
        self._lock = threading.Lock()
        self._model_loaded = False

    def ensure_model(self) -> None:
        with self._lock:
            if not self._model_loaded:
                self._client.pull(MODEL_NAME)
                self._model_loaded = True

    def chat(
        self,
        messages: List[Dict[str, str]],
        tools: Optional[List[Dict[str, Any]]] = None,
        think: Optional[bool] = None,
    ) -> Dict[str, Any]:
        self.ensure_model()
        with self._lock:
            options: Dict[str, Any] = {"num_ctx": MODEL_NUM_CTX}
            if think is None:
                think = MODEL_THINK
            start = time.perf_counter()
            response = self._client.chat(
                model=MODEL_NAME,
                messages=messages,
                tools=tools,
                think=think,
                options=options,
            )
            latency_ms = int((time.perf_counter() - start) * 1000)
        return {
            "message": response.get("message", {}),
            "latency_ms": latency_ms,
            "total_duration": response.get("total_duration"),
            "prompt_eval_count": response.get("prompt_eval_count"),
            "eval_count": response.get("eval_count"),
        }
