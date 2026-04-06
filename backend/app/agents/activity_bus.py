"""Real-time activity bus — broadcasts events via WebSocket AND persists to DB."""
import asyncio
from datetime import datetime, timezone
from backend.app.database import AsyncSessionLocal


class AgentActivityBus:
    def __init__(self):
        self._subscribers: list[asyncio.Queue] = []

    def subscribe(self) -> asyncio.Queue:
        q: asyncio.Queue = asyncio.Queue()
        self._subscribers.append(q)
        return q

    def unsubscribe(self, q: asyncio.Queue):
        if q in self._subscribers:
            self._subscribers.remove(q)

    async def publish(self, event: dict):
        event["timestamp"] = datetime.now(timezone.utc).isoformat()
        # Broadcast to WebSocket subscribers
        for q in self._subscribers:
            await q.put(event)
        # Persist to DB (fire-and-forget, don't block)
        asyncio.create_task(self._persist(event))

    async def _persist(self, event: dict):
        try:
            from backend.app.models.activity import AgentActivityLog
            async with AsyncSessionLocal() as session:
                session.add(AgentActivityLog(
                    type=event.get("type", ""),
                    agent=event.get("agent"),
                    detail=event.get("detail"),
                    tools=event.get("tools"),
                ))
                await session.commit()
        except Exception:
            pass  # Don't crash the bus if DB write fails


activity_bus = AgentActivityBus()
