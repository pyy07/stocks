from __future__ import annotations

import asyncio
import logging
import uuid
from collections import defaultdict
from typing import Awaitable, Callable

from stocks.events.models import DomainEvent
from stocks.storage.db import get_db

logger = logging.getLogger(__name__)

Listener = Callable[[DomainEvent], Awaitable[None] | None]


class EventBus:
    def __init__(self) -> None:
        self._listeners: dict[str, list[Listener]] = defaultdict(list)
        self._debounce: dict[str, float] = {}
        self.debounce_seconds = 60.0

    def subscribe(self, event_type: str, listener: Listener) -> None:
        self._listeners[event_type].append(listener)

    async def publish(self, event: DomainEvent) -> None:
        if event.id is None:
            event.id = str(uuid.uuid4())
        get_db().insert_event(event.id, event.event_type, event.symbol, event.payload, event.ts)
        listeners = list(self._listeners.get(event.event_type, [])) + list(self._listeners.get("*", []))
        for listener in listeners:
            try:
                result = listener(event)
                if asyncio.iscoroutine(result):
                    await result
            except Exception as e:
                logger.exception("listener error: %s", e)

    def should_debounce(self, key: str) -> bool:
        import time

        now = time.time()
        last = self._debounce.get(key, 0)
        if now - last < self.debounce_seconds:
            return True
        self._debounce[key] = now
        return False


_bus: EventBus | None = None


def get_bus() -> EventBus:
    global _bus
    if _bus is None:
        _bus = EventBus()
    return _bus
