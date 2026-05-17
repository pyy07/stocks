from __future__ import annotations

from stocks.providers.chain import ProviderChain


def fetch_order_book(symbol: str) -> dict:
    return ProviderChain().fetch_order_book(symbol)
