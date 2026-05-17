from __future__ import annotations

from stocks.providers.chain import ProviderChain


def fetch_fundamental(symbol: str) -> dict:
    return ProviderChain().fetch_fundamental(symbol)
