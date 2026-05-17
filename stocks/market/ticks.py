from __future__ import annotations

from stocks.providers.chain import ProviderChain


def fetch_ticks(symbol: str, limit: int = 200, date: str | None = None) -> dict:
    return ProviderChain().fetch_ticks(symbol, limit=limit, date=date)
