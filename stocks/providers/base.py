from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import date, datetime

import pandas as pd

# 支持的 K 线周期
FREQ_1D = "1d"
FREQ_5M = "5m"
SUPPORTED_FREQS = (FREQ_1D, FREQ_5M)


class DataProvider(ABC):
    name: str = "base"

    @abstractmethod
    def fetch_bars(self, symbol: str, start: datetime, end: datetime, freq: str = FREQ_1D) -> pd.DataFrame:
        """返回 columns: symbol, freq, trade_date(datetime), open, high, low, close, volume, amount, source."""

    def fetch_daily_bars(self, symbol: str, start: date, end: date) -> pd.DataFrame:
        start_dt = datetime.combine(start, datetime.min.time())
        end_dt = datetime.combine(end, datetime.max.time())
        return self.fetch_bars(symbol, start_dt, end_dt, freq=FREQ_1D)

    @abstractmethod
    def fetch_quote(self, symbol: str) -> dict:
        """返回最新快照."""

    def fetch_stock_list(self) -> pd.DataFrame:
        return pd.DataFrame()
