import uuid
from fastapi import APIRouter, Query, WebSocket, WebSocketDisconnect
from app.core.security import decode_access_token
from app.core.websocket import ws_manager

router = APIRouter(tags=["Realtime WebSockets"])


@router.websocket("/ws")
async def websocket_endpoint(
    websocket: WebSocket,
    token: str = Query(...),
    project_id: str | None = Query(default=None),
):
    try:
        payload = decode_access_token(token)
        user_id = str(uuid.UUID(payload["sub"]))
    except Exception:
        await websocket.close(code=4001)
        return

    await ws_manager.connect(websocket, user_id=user_id, project_id=project_id)
    try:
        await websocket.send_json({"event": "CONNECTED", "user_id": user_id, "project_id": project_id})
        while True:
            msg = await websocket.receive_text()
            if msg == "ping":
                await websocket.send_text("pong")
    except WebSocketDisconnect:
        await ws_manager.disconnect(websocket, user_id=user_id, project_id=project_id)
    except Exception:
        await ws_manager.disconnect(websocket, user_id=user_id, project_id=project_id)
