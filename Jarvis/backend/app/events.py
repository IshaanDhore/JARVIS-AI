import json
from typing import Any, Dict, Set

from fastapi import WebSocket


class ConnectionManager:
    def __init__(self) -> None:
        self._connections: Set[WebSocket] = set()
        self._authenticated: Set[WebSocket] = set()

    async def connect(self, websocket: WebSocket) -> None:
        await websocket.accept()
        self._connections.add(websocket)

    def disconnect(self, websocket: WebSocket) -> None:
        self._connections.discard(websocket)
        self._authenticated.discard(websocket)

    def mark_authenticated(self, websocket: WebSocket) -> None:
        self._authenticated.add(websocket)

    def is_authenticated(self, websocket: WebSocket) -> bool:
        return websocket in self._authenticated

    async def send_personal(self, websocket: WebSocket, message: Dict[str, Any]) -> None:
        await websocket.send_text(json.dumps(message))

    async def broadcast(self, message: Dict[str, Any]) -> None:
        text = json.dumps(message)
        for ws in list(self._connections):
            try:
                await ws.send_text(text)
            except Exception:
                self.disconnect(ws)


manager = ConnectionManager()
