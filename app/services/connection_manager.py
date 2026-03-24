import asyncio
from collections import defaultdict
from typing import Dict, List
from fastapi import WebSocket
import json


class ConnectionManager:
    def __init__(self):
        # user_id -> list of subscriber WebSocket connections
        self.subscribers: Dict[str, List[WebSocket]] = defaultdict(list)

    async def subscribe(self, user_id: str, websocket: WebSocket):
        self.subscribers[user_id].append(websocket)

    def unsubscribe(self, user_id: str, websocket: WebSocket):
        if user_id in self.subscribers:
            self.subscribers[user_id] = [
                ws for ws in self.subscribers[user_id] if ws != websocket
            ]
            if not self.subscribers[user_id]:
                del self.subscribers[user_id]

    async def broadcast(self, user_id: str, data: dict):
        """Push new IoT data to all subscribers of a user."""
        if user_id not in self.subscribers:
            return

        message = json.dumps({
            "event": "NEW_DATA",
            "data": data,
        })

        dead_connections = []
        for ws in self.subscribers[user_id]:
            try:
                await ws.send_text(message)
            except Exception:
                dead_connections.append(ws)

        for ws in dead_connections:
            self.unsubscribe(user_id, ws)


manager = ConnectionManager()
