import asyncio
import json

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from backend.app.agents.activity_bus import activity_bus

router = APIRouter()


@router.websocket("/ws/agent-activity")
async def agent_activity(ws: WebSocket):
    await ws.accept()
    queue = activity_bus.subscribe()
    try:
        while True:
            event = await asyncio.wait_for(queue.get(), timeout=30.0)
            await ws.send_text(json.dumps(event))
    except asyncio.TimeoutError:
        # Send heartbeat on timeout to keep connection alive
        await ws.send_text(json.dumps({"type": "heartbeat"}))
    except WebSocketDisconnect:
        pass
    finally:
        activity_bus.unsubscribe(queue)
