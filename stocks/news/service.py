from __future__ import annotations

import os
from contextlib import contextmanager
from datetime import datetime

from stocks.providers.akshare_provider import AkShareProvider
from stocks.universe.symbols import normalize_symbol


@contextmanager
def _without_proxy():
    """AkShare 走东方财富，系统代理常导致失败."""
    saved: dict[str, str] = {}
    for key in ("HTTP_PROXY", "HTTPS_PROXY", "http_proxy", "https_proxy", "ALL_PROXY", "all_proxy"):
        if key in os.environ:
            saved[key] = os.environ.pop(key)
    try:
        yield
    finally:
        os.environ.update(saved)


def _parse_time(s: str) -> datetime:
    s = (s or "").strip()
    if not s:
        return datetime.min
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d"):
        try:
            return datetime.strptime(s[: len(fmt)], fmt)
        except ValueError:
            continue
    try:
        return datetime.fromisoformat(s.replace("Z", "+00:00").split("+")[0])
    except ValueError:
        return datetime.min


def fetch_media_feed(symbol: str, news_limit: int = 20, report_limit: int = 20) -> dict:
    sym = normalize_symbol(symbol)
    provider = AkShareProvider()
    with _without_proxy():
        news = provider.fetch_news(sym, limit=news_limit)
        reports = provider.fetch_research_reports(sym, limit=report_limit)

    for item in news:
        item["item_type"] = "news"
        item["sort_ts"] = _parse_time(str(item.get("published_at", ""))).isoformat()
    for item in reports:
        item["item_type"] = "report"
        ts = item.get("published_at")
        if hasattr(ts, "isoformat"):
            item["sort_ts"] = ts.isoformat()
        else:
            item["sort_ts"] = _parse_time(str(ts or "")).isoformat()

    merged = sorted(news + reports, key=lambda x: x.get("sort_ts", ""), reverse=True)
    return {
        "symbol": sym,
        "news": news,
        "reports": reports,
        "items": merged,
    }
