from __future__ import annotations

from datetime import date, timedelta

import akshare as ak
import pandas as pd

_calendar: set[date] | None = None


def _load_calendar() -> set[date]:
    global _calendar
    if _calendar is not None:
        return _calendar
    try:
        df = ak.tool_trade_date_hist_sina()
        col = "trade_date" if "trade_date" in df.columns else df.columns[0]
        _calendar = set(pd.to_datetime(df[col]).dt.date.tolist())
    except Exception:
        # 简单回退：仅排除周末
        _calendar = set()
    return _calendar


def is_trading_day(d: date) -> bool:
    cal = _load_calendar()
    if cal:
        return d in cal
    return d.weekday() < 5


def prev_trading_day(d: date | None = None) -> date:
    d = d or date.today()
    cur = d - timedelta(days=1)
    for _ in range(30):
        if is_trading_day(cur):
            return cur
        cur -= timedelta(days=1)
    return cur
