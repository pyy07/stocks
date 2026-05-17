from __future__ import annotations

import json
from contextlib import asynccontextmanager
from datetime import date
from pathlib import Path

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel

from stocks.advice.engine import AdviceEngine
from stocks.backtest.engine import BacktestEngine
from stocks.config import load_config
from stocks.events.bus import get_bus
from stocks.events.monitor import get_monitor
from stocks.fundamental.service import fetch_fundamental
from stocks.market.order_book import fetch_order_book
from stocks.market.ticks import fetch_ticks
from stocks.news.service import fetch_media_feed
from stocks.indicators.technical import compute_all
from stocks.providers.chain import ProviderChain
from stocks.screening.engine import run_screen
from stocks.storage.db import _df_to_records, get_db, reset_db
from stocks.strategy.yaml_strategy import load_yaml_strategy
from stocks.universe.sync import sync_bars, sync_universe
from stocks.universe.symbols import normalize_symbol
from stocks.watchlist.manager import WatchlistManager

@asynccontextmanager
async def lifespan(app: FastAPI):
    get_db().init_schema()
    _setup_bus_hooks()
    wl = WatchlistManager()
    if wl.all_symbols():
        try:
            sync_bars(wl.all_symbols(), days=120)
        except Exception:
            pass
    yield
    await get_monitor().stop()
    reset_db()


app = FastAPI(title="Stocks API", version="0.1.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

_ws_clients: list[WebSocket] = []


async def _broadcast(event: dict) -> None:
    dead = []
    for ws in _ws_clients:
        try:
            await ws.send_json(event)
        except Exception:
            dead.append(ws)
    for ws in dead:
        _ws_clients.remove(ws)


def _setup_bus_hooks() -> None:
    bus = get_bus()

    async def forward(event):
        await _broadcast(
            {
                "event_type": event.event_type,
                "symbol": event.symbol,
                "payload": event.payload,
                "ts": event.ts.isoformat(),
                "id": event.id,
            }
        )

    bus.subscribe("*", forward)


@app.get("/api/health")
def health():
    return {"status": "ok", "monitor": get_monitor().running}


@app.get("/api/watchlist")
def api_watchlist():
    wl = WatchlistManager()
    chain = ProviderChain()
    items = []
    for sym in wl.all_symbols():
        try:
            q = chain.fetch_quote(sym)
            items.append(q)
        except Exception as e:
            items.append({"symbol": sym, "error": str(e)})
    return {"symbols": wl.all_symbols(), "quotes": items}


@app.get("/api/quote")
def api_quote(symbol: str):
    return ProviderChain().fetch_quote(symbol)


@app.get("/api/bars")
def api_bars(symbol: str, freq: str = "1d", limit: int = 120):
    df = get_db().get_bars(symbol, freq=freq, limit=limit)
    return {"data": _df_to_records(df)}


@app.get("/api/indicators")
def api_indicators(symbol: str, limit: int = 120, freq: str = "1d"):
    df = get_db().get_bars(symbol, limit=limit, freq=freq)
    if df.empty:
        return {"data": []}
    ind = compute_all(df)
    return {"data": _df_to_records(ind)}


@app.get("/api/advice")
def api_advice(symbol: str | None = None, limit: int = 50):
    return {"data": get_db().list_advice(symbol, limit)}


@app.post("/api/advice/generate")
def api_advice_generate(symbol: str):
    a = AdviceEngine().advise(symbol)
    for k in ("ts",):
        if k in a and hasattr(a[k], "isoformat"):
            a[k] = a[k].isoformat()
    return a


@app.get("/api/fundamental")
def api_fundamental(symbol: str):
    return fetch_fundamental(symbol)


@app.get("/api/ticks")
def api_ticks(symbol: str, limit: int = 200, date: str | None = None):
    try:
        sym = normalize_symbol(symbol)
    except ValueError as e:
        raise HTTPException(400, str(e)) from e
    if limit < 1 or limit > 800:
        raise HTTPException(400, "limit 须在 1~800 之间")
    try:
        return fetch_ticks(sym, limit=limit, date=date)
    except ValueError as e:
        raise HTTPException(404, str(e)) from e


@app.get("/api/order-book")
def api_order_book(symbol: str):
    try:
        sym = normalize_symbol(symbol)
    except ValueError as e:
        raise HTTPException(400, str(e)) from e
    try:
        return fetch_order_book(sym)
    except ValueError as e:
        raise HTTPException(404, str(e)) from e


@app.get("/api/media")
def api_media(symbol: str, news_limit: int = 20, report_limit: int = 20):
    try:
        sym = normalize_symbol(symbol)
    except ValueError as e:
        raise HTTPException(400, str(e)) from e
    return fetch_media_feed(sym, news_limit=news_limit, report_limit=report_limit)


@app.get("/api/events")
def api_events(symbol: str | None = None, limit: int = 50):
    return {"data": get_db().list_events(symbol, limit)}


@app.post("/api/monitor/start")
async def monitor_start():
    await get_monitor().start()
    return {"running": True}


@app.post("/api/monitor/stop")
async def monitor_stop():
    await get_monitor().stop()
    return {"running": False}


@app.get("/api/monitor/status")
def monitor_status():
    return {"running": get_monitor().running}


class BacktestRequest(BaseModel):
    strategy_path: str
    symbol: str
    start: str
    end: str


@app.post("/api/backtest/run")
def api_backtest_run(req: BacktestRequest):
    strategy = load_yaml_strategy(Path(req.strategy_path))
    result = BacktestEngine().run(
        strategy,
        req.symbol,
        date.fromisoformat(req.start),
        date.fromisoformat(req.end),
    )
    return result


@app.get("/api/backtest/{run_id}")
def api_backtest_get(run_id: str):
    run = get_db().get_backtest_run(run_id)
    if not run:
        return {"error": "not found"}
    for k in ("created_at",):
        if k in run and hasattr(run[k], "isoformat"):
            run[k] = run[k].isoformat()
    if "start_date" in run and hasattr(run["start_date"], "isoformat"):
        run["start_date"] = str(run["start_date"])
    if "end_date" in run and hasattr(run["end_date"], "isoformat"):
        run["end_date"] = str(run["end_date"])
    return run


@app.get("/api/strategies")
def api_strategies():
    root = Path(__file__).resolve().parent.parent.parent / "strategies"
    items = []
    for p in root.glob("*.yaml"):
        items.append({"name": p.stem, "path": str(p)})
    for p in root.glob("*.py"):
        if p.name != "__init__.py":
            items.append({"name": p.stem, "path": str(p)})
    return {"data": items}


@app.post("/api/sync")
def api_sync(freq: str = "1d", days: int = 365):
    n = sync_universe()
    m = sync_bars(WatchlistManager().all_symbols(), days=days, freq=freq)
    return {"securities": n, "bars_rows": m, "freq": freq}


@app.post("/api/watchlist/add")
def api_watchlist_add(symbol: str):
    sym = normalize_symbol(symbol)
    WatchlistManager().add(sym)
    return {"ok": True, "symbol": sym}


@app.delete("/api/watchlist/remove")
def api_watchlist_remove(symbol: str):
    sym = normalize_symbol(symbol)
    WatchlistManager().remove(sym)
    return {"ok": True, "symbol": sym}


@app.get("/api/db/meta")
def api_db_meta():
    db = get_db()
    cfg = load_config()
    return {
        "path": str(db.path),
        "tables": db.list_tables_meta(),
        "bars_by_freq": db.bars_freq_counts(),
    }


@app.get("/api/db/symbol-summary")
def api_db_symbol_summary(symbol: str):
    try:
        sym = normalize_symbol(symbol)
    except ValueError as e:
        raise HTTPException(400, str(e)) from e
    return get_db().symbol_summary(sym)


@app.get("/api/db/query")
def api_db_query(
    table: str,
    limit: int = 100,
    offset: int = 0,
    symbol: str | None = None,
    freq: str | None = None,
):
    try:
        if symbol:
            symbol = normalize_symbol(symbol)
    except ValueError as e:
        raise HTTPException(400, str(e)) from e
    try:
        return get_db().query_table(table, limit=limit, offset=offset, symbol=symbol, freq=freq)
    except ValueError as e:
        raise HTTPException(400, str(e)) from e


@app.websocket("/ws/events")
async def ws_events(websocket: WebSocket):
    await websocket.accept()
    _ws_clients.append(websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        pass
    finally:
        if websocket in _ws_clients:
            _ws_clients.remove(websocket)


# 前端静态资源 + SPA 回退（路由始终注册；构建完成前返回 503）
_web_dist = Path(__file__).resolve().parent.parent.parent / "web" / "dist"
_web_dist_resolved = _web_dist.resolve()
_index_html = _web_dist / "index.html"


def _frontend_not_ready() -> None:
    raise HTTPException(
        status_code=503,
        detail="前端尚未就绪，请稍候刷新（开发模式请等待 npm build:watch 首次构建完成）",
    )


def _resolve_static_asset(relative_path: str) -> Path | None:
    if not relative_path or ".." in relative_path:
        return None
    asset = (_web_dist / relative_path).resolve()
    try:
        asset.relative_to(_web_dist_resolved)
    except ValueError:
        return None
    return asset if asset.is_file() else None


@app.get("/")
async def serve_frontend_root():
    if not _index_html.is_file():
        _frontend_not_ready()
    return FileResponse(_index_html)


@app.get("/{full_path:path}")
async def serve_frontend(full_path: str):
    if full_path.startswith("api") or full_path == "api":
        raise HTTPException(status_code=404, detail="Not Found")
    asset = _resolve_static_asset(full_path)
    if asset is not None:
        return FileResponse(asset)
    if not _index_html.is_file():
        _frontend_not_ready()
    return FileResponse(_index_html)
