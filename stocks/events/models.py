from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any


@dataclass
class DomainEvent:
    event_type: str
    symbol: str | None = None
    payload: dict[str, Any] = field(default_factory=dict)
    ts: datetime = field(default_factory=datetime.now)
    id: str | None = None
