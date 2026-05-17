from __future__ import annotations

import logging
from datetime import date, datetime, timedelta

from stocks.providers.base import FREQ_1D, FREQ_5M, SUPPORTED_FREQS

logger = logging.getLogger(__name__)
from stocks.providers.chain import ProviderChain
from stocks.storage.db import get_db
from stocks.universe.symbols import normalize_symbol

# 5 分钟线默认同步最近 N 个交易日（约 48 条/日 * N）
DEFAULT_5M_DAYS = 10


def sync_universe() -> int:
    chain = ProviderChain()
    df = chain.fetch_stock_list()
    if df.empty:
        from stocks.providers.akshare_provider import AkShareProvider

        df = AkShareProvider().fetch_stock_list()
    get_db().upsert_securities(df.to_dict("records"))
    return len(df)


def sync_bars(
    symbols: list[str] | None = None,
    days: int = 365,
    freq: str = FREQ_1D,
) -> int:
    if freq not in SUPPORTED_FREQS:
        raise ValueError(f"不支持周期 {freq}，可选: {SUPPORTED_FREQS}")
    db = get_db()
    chain = ProviderChain()
    end = datetime.now()
    if freq == FREQ_5M:
        days = min(days, DEFAULT_5M_DAYS) if days > DEFAULT_5M_DAYS else days
        start = end - timedelta(days=days)
    else:
        start = datetime.combine((date.today() - timedelta(days=days)), datetime.min.time())
    if not symbols:
        sec = db.list_securities(limit=50)
        symbols = sec["symbol"].tolist() if not sec.empty else ["600519.SH", "000001.SZ"]
    total = 0
    for raw in symbols:
        sym = normalize_symbol(raw)
        last_ts = db.last_bar_time(sym, freq=freq)
        if last_ts:
            if freq == FREQ_5M:
                s = last_ts + timedelta(minutes=5)
            else:
                s = datetime.combine(last_ts.date() + timedelta(days=1), datetime.min.time())
        else:
            s = start
        if s > end:
            continue
        try:
            # 增量同步时主源空表表示已最新，不应再请求 akshare
            df = chain.fetch_bars(sym, s, end, freq=freq, fallback_on_empty=last_ts is None)
        except Exception as e:
            logger.warning("同步 %s %s 失败: %s", sym, freq, e)
            continue
        if df.empty:
            if last_ts:
                logger.info("同步 %s %s：已是最新（末根 %s）", sym, freq, last_ts)
            continue
        total += db.upsert_bars(df)
    return total
