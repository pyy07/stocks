from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import datetime
from typing import Protocol

from stocks.storage.db import get_db


@dataclass
class OrderRequest:
    symbol: str
    side: str
    qty: int
    price_type: str = "market"


@dataclass
class OrderResult:
    order_id: str
    status: str
    message: str
    is_simulated: bool = True


class BrokerAdapter(Protocol):
    def place_order(self, req: OrderRequest) -> OrderResult: ...
    def cancel_order(self, order_id: str) -> OrderResult: ...


class MockBroker:
    def place_order(self, req: OrderRequest) -> OrderResult:
        oid = str(uuid.uuid4())
        get_db().conn.execute(
            """
            INSERT INTO orders VALUES (?,?,?,?,?,?,?,?)
            """,
            [oid, req.symbol, req.side, req.qty, req.price_type, "filled", True, datetime.now()],
        )
        return OrderResult(
            order_id=oid,
            status="filled",
            message="模拟成交，非实盘",
            is_simulated=True,
        )

    def cancel_order(self, order_id: str) -> OrderResult:
        return OrderResult(order_id=order_id, status="cancelled", message="模拟撤单", is_simulated=True)
