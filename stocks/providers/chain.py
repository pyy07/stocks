from __future__ import annotations

import logging
from datetime import date, datetime

import pandas as pd

from stocks.config import load_config
from stocks.providers.akshare_provider import AkShareProvider
from stocks.providers.base import FREQ_1D, DataProvider
from stocks.providers.mootdx_provider import MootdxProvider

logger = logging.getLogger(__name__)


class ProviderChain(DataProvider):
    name = "chain"

    def __init__(self, providers: list[DataProvider] | None = None) -> None:
        if providers is not None:
            self._providers = providers
        else:
            cfg = load_config()
            mapping = {"mootdx": MootdxProvider, "akshare": AkShareProvider}
            self._providers = []
            for p in cfg.providers:
                cls = mapping.get(p)
                if cls:
                    self._providers.append(cls())

    def fetch_bars(
        self,
        symbol: str,
        start: datetime,
        end: datetime,
        freq: str = FREQ_1D,
        *,
        fallback_on_empty: bool = True,
    ) -> pd.DataFrame:
        """按 config.providers 顺序拉取；前序源抛错时降级。空表是否降级由 fallback_on_empty 控制。"""
        last_err: Exception | None = None
        for i, p in enumerate(self._providers):
            try:
                df = p.fetch_bars(symbol, start, end, freq=freq)
                if df is None:
                    df = pd.DataFrame()
                if not df.empty:
                    return df
                if i == 0 and fallback_on_empty and len(self._providers) > 1:
                    continue
                return df
            except Exception as e:
                logger.warning("provider %s bars(%s) failed: %s", p.name, freq, e)
                last_err = e
        if last_err:
            raise last_err
        return pd.DataFrame()

    def fetch_daily_bars(self, symbol: str, start: date, end: date) -> pd.DataFrame:
        start_dt = datetime.combine(start, datetime.min.time())
        end_dt = datetime.combine(end, datetime.max.time())
        return self.fetch_bars(symbol, start_dt, end_dt, freq=FREQ_1D)

    def fetch_quote(self, symbol: str) -> dict:
        last_err: Exception | None = None
        for p in self._providers:
            try:
                return p.fetch_quote(symbol)
            except Exception as e:
                logger.warning("provider %s quote failed: %s", p.name, e)
                last_err = e
        if last_err:
            raise last_err
        raise ValueError(f"无法获取行情: {symbol}")

    def fetch_ticks(self, symbol: str, limit: int = 200, date: str | None = None) -> dict:
        last_err: Exception | None = None
        for p in self._providers:
            fn = getattr(p, "fetch_ticks", None)
            if fn is None:
                continue
            try:
                return fn(symbol, limit=limit, date=date)
            except Exception as e:
                logger.warning("provider %s ticks failed: %s", p.name, e)
                last_err = e
        if last_err:
            raise last_err
        raise ValueError(f"无法获取分笔: {symbol}")

    def fetch_order_book(self, symbol: str) -> dict:
        last_err: Exception | None = None
        for p in self._providers:
            fn = getattr(p, "fetch_order_book", None)
            if fn is None:
                continue
            try:
                return fn(symbol)
            except Exception as e:
                logger.warning("provider %s order_book failed: %s", p.name, e)
                last_err = e
        if last_err:
            raise last_err
        raise ValueError(f"无法获取盘口: {symbol}")

    def fetch_fundamental(self, symbol: str) -> dict:
        last_err: Exception | None = None
        for p in self._providers:
            fn = getattr(p, "fetch_fundamental", None)
            if fn is None:
                continue
            try:
                return fn(symbol)
            except Exception as e:
                logger.warning("provider %s fundamental failed: %s", p.name, e)
                last_err = e
        if last_err:
            raise last_err
        raise ValueError(f"无法获取基本面: {symbol}")

    def fetch_stock_list(self) -> pd.DataFrame:
        for p in self._providers:
            if hasattr(p, "fetch_stock_list"):
                try:
                    df = p.fetch_stock_list()
                    if df is not None and not df.empty:
                        return df
                except Exception as e:
                    logger.warning("provider %s list failed: %s", p.name, e)
        return pd.DataFrame()
