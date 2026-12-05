import asyncio
import json
from collections import defaultdict
from datetime import datetime, timezone
from typing import Any
from fastapi import WebSocket


class ConnectionManager:
    """Manages active WebSocket connections partitioned by user ID and project ID."""

    def __init__(self):
        self.project_rooms: dict[str, set[WebSocket]] = defaultdict(set)
        self.user_connections: dict[str, set[WebSocket]] = defaultdict(set)
        self._lock = asyncio.Lock()

    async def connect(self, websocket: WebSocket, user_id: str, project_id: str | None = None):
        await websocket.accept()
        async with self._lock:
            self.user_connections[user_id].add(websocket)
            if project_id:
                self.project_rooms[project_id].add(websocket)

    async def disconnect(self, websocket: WebSocket, user_id: str, project_id: str | None = None):
        async with self._lock:
            self.user_connections[user_id].discard(websocket)
            if not self.user_connections[user_id]:
                self.user_connections.pop(user_id, None)
            if project_id:
                self.project_rooms[project_id].discard(websocket)
                if not self.project_rooms[project_id]:
                    self.project_rooms.pop(project_id, None)

    async def broadcast_to_project(self, project_id: str, event_type: str, data: dict[str, Any]):
        payload = json.dumps(
            {
                "event": event_type,
                "project_id": project_id,
                "data": data,
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }
        )
        sockets = list(self.project_rooms.get(project_id, set()))
        for ws in sockets:
            try:
                await ws.send_text(payload)
            except Exception:
                pass

    async def send_to_user(self, user_id: str, event_type: str, data: dict[str, Any]):
        payload = json.dumps(
            {
                "event": event_type,
                "user_id": user_id,
                "data": data,
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }
        )
        sockets = list(self.user_connections.get(user_id, set()))
        for ws in sockets:
            try:
                await ws.send_text(payload)
            except Exception:
                pass


ws_manager = ConnectionManager()
