from __future__ import annotations

from datetime import date, datetime, time

from stocks.universe.calendar import is_trading_day, prev_trading_day

# A 股连续竞价时段（不含集合竞价）
_MORNING = (time(9, 30), time(11, 30))
_AFTERNOON = (time(13, 0), time(15, 0))


def is_trading_session(now: datetime | None = None) -> bool:
    now = now or datetime.now()
    if not is_trading_day(now.date()):
        return False
    t = now.time()
    return _in_range(t, *_MORNING) or _in_range(t, *_AFTERNOON)


def _in_range(t: time, start: time, end: time) -> bool:
    return start <= t <= end


def tick_trade_date(now: datetime | None = None) -> date:
    """分笔查询使用的交易日：盘中为今日，否则为上一交易日。"""
    now = now or datetime.now()
    if is_trading_session(now):
        return now.date()
    if is_trading_day(now.date()) and now.time() < _MORNING[0]:
        return now.date()
    return prev_trading_day(now.date())
