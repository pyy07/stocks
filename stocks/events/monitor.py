from __future__ import annotations

import asyncio
import logging
import uuid
from datetime import datetime

from stocks.advice.engine import AdviceEngine
from stocks.config import load_config
from stocks.events.bus import get_bus
from stocks.events.models import DomainEvent
from stocks.fundamental.service import fetch_fundamental
from stocks.indicators.technical import compute_all, detect_signals
from stocks.providers.akshare_provider import AkShareProvider
from stocks.providers.chain import ProviderChain
from stocks.storage.db import get_db
from stocks.universe.calendar import is_trading_day
from stocks.watchlist.manager import WatchlistManager

logger = logging.getLogger(__name__)


class MonitorService:
    def __init__(self) -> None:
        self._task: asyncio.Task | None = None
        self._running = False
        self._last_prices: dict[str, float] = {}
        self._last_fundamental: dict[str, float] = {}

    @property
    def running(self) -> bool:
        return self._running

    async def start(self) -> None:
        if self._running:
            return
        self._running = True
        bus = get_bus()
        advice = AdviceEngine()
        bus.subscribe("SignalTriggered", lambda e: self._on_signal(e, advice))
        bus.subscribe("NewsReceived", lambda e: self._on_news(e, advice))
        self._task = asyncio.create_task(self._loop())

    async def stop(self) -> None:
        self._running = False
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
            self._task = None

    async def _loop(self) -> None:
        cfg = load_config()
        while self._running:
            try:
                if is_trading_day(datetime.now().date()):
                    await self._poll_quotes()
                    await self._poll_news()
                await asyncio.sleep(cfg.monitor_interval)
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.exception("monitor loop: %s", e)
                await asyncio.sleep(cfg.monitor_interval)

    async def _poll_quotes(self) -> None:
        bus = get_bus()
        chain = ProviderChain()
        wl = WatchlistManager()
        for sym in wl.all_symbols():
            try:
                q = chain.fetch_quote(sym)
            except Exception:
                continue
            price = q["price"]
            prev = self._last_prices.get(sym)
            self._last_prices[sym] = price
            await bus.publish(
                DomainEvent(
                    event_type="QuoteUpdated",
                    symbol=sym,
                    payload=q,
                )
            )
            if prev is not None and prev != price:
                bars = get_db().get_bars(sym, limit=120)
                if len(bars) >= 30:
                    signals = detect_signals(compute_all(bars))
                    if signals:
                        await bus.publish(
                            DomainEvent(
                                event_type="SignalTriggered",
                                symbol=sym,
                                payload={"signals": signals, "price": price},
                            )
                        )

    async def _poll_news(self) -> None:
        cfg = load_config()
        bus = get_bus()
        news_provider = AkShareProvider()
        for sym in WatchlistManager().all_symbols():
            for item in news_provider.fetch_news(sym, limit=3):
                title = item.get("title", "")
                if not any(kw in title for kw in cfg.news_keywords):
                    continue
                eid = str(uuid.uuid5(uuid.NAMESPACE_DNS, f"{sym}:{title}"))
                await bus.publish(
                    DomainEvent(
                        id=eid,
                        event_type="NewsReceived",
                        symbol=sym,
                        payload=item,
                    )
                )

    async def _on_signal(self, event: DomainEvent, advice: AdviceEngine) -> None:
        bus = get_bus()
        sym = event.symbol or ""
        key = f"advice:{sym}:signal"
        if bus.should_debounce(key):
            return
        a = advice.advise(sym, trigger_event_id=event.id)
        await bus.publish(
            DomainEvent(
                event_type="AdviceGenerated",
                symbol=sym,
                payload=a,
            )
        )

    async def _on_news(self, event: DomainEvent, advice: AdviceEngine) -> None:
        bus = get_bus()
        sym = event.symbol or ""
        title = event.payload.get("title", "")
        key = f"advice:{sym}:news"
        if bus.should_debounce(key):
            return
        a = advice.advise(sym, trigger_event_id=event.id, news_title=title)
        await bus.publish(
            DomainEvent(
                event_type="AdviceGenerated",
                symbol=sym,
                payload=a,
            )
        )


_monitor: MonitorService | None = None


def get_monitor() -> MonitorService:
    global _monitor
    if _monitor is None:
        _monitor = MonitorService()
    return _monitor
