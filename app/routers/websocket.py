import json
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Query, status

from app.core.dependencies import get_current_user_ws
from app.database import get_db
from app.models.iot import IoTDataIngest
from app.services.connection_manager import manager
from app.routers.iot import validate_user_active, store_and_broadcast
from pydantic import ValidationError

router = APIRouter(tags=["websocket"])


@router.websocket("/ws/ingest")
async def ws_ingest(
    websocket: WebSocket,
    token: str = Query(...),
):
    user = await get_current_user_ws(token)
    if not user:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return

    await websocket.accept()
    try:
        while True:
            raw = await websocket.receive_text()
            try:
                data = IoTDataIngest(**json.loads(raw))
            except (ValidationError, json.JSONDecodeError) as e:
                await websocket.send_text(json.dumps({"error": str(e)}))
                continue

            db = get_db()
            try:
                await validate_user_active(data.user_id, db)
            except Exception as e:
                await websocket.send_text(json.dumps({"error": str(e)}))
                continue

            await store_and_broadcast(data, db)
            await websocket.send_text(json.dumps({"status": "ok", "message": "Data ingested"}))

    except WebSocketDisconnect:
        pass


@router.websocket("/ws/subscribe")
async def ws_subscribe(
    websocket: WebSocket,
    user_id: str = Query(...),
    token: str = Query(...),
):
    user = await get_current_user_ws(token)
    if not user:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return

    db = get_db()
    iot_user = await db.users.find_one({"user_id": user_id})
    if not iot_user:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return

    await websocket.accept()
    await manager.subscribe(user_id, websocket)
    try:
        while True:
            # Keep connection alive, wait for disconnect
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.unsubscribe(user_id, websocket)
