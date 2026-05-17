from __future__ import annotations

import subprocess
import sys
import time
from datetime import date, timedelta
from pathlib import Path

import typer
import uvicorn

from stocks.advice.engine import AdviceEngine
from stocks.backtest.engine import BacktestEngine
from stocks.broker.mock import MockBroker, OrderRequest
from stocks.config import load_config
from stocks.events.monitor import get_monitor
from stocks.screening.engine import run_screen
from stocks.storage.db import Database, get_db, reset_db
from stocks.strategy.yaml_strategy import load_yaml_strategy
from stocks.universe.sync import sync_bars, sync_universe
from stocks.watchlist.manager import WatchlistManager

app = typer.Typer(help="A股投研分析平台 CLI", no_args_is_help=True)


@app.command("init-db")
def init_db():
    """初始化 DuckDB 数据库."""
    import shutil

    cfg = load_config()
    try:
        db = Database()
        db.init_schema()
        path = db.path
        db.close()
        reset_db()
    except RuntimeError as e:
        typer.echo(str(e), err=True)
        raise typer.Exit(1) from e
    root = Path(__file__).resolve().parent.parent.parent
    if not cfg.watchlist_path.exists():
        shutil.copy(root / "examples/watchlist.yaml", cfg.watchlist_path)
    if not cfg.advice_policy_path.exists():
        shutil.copy(root / "examples/advice_policy.yaml", cfg.advice_policy_path)
    typer.echo(f"数据库已初始化: {path}")


@app.command("sync")
def sync(
    symbols: list[str] = typer.Option(None, "--symbols", "-s", help="股票代码"),
    universe: bool = typer.Option(False, "--universe", help="同步股票池"),
    days: int = typer.Option(365, help="历史天数"),
    freq: str = typer.Option("1d", "--freq", "-f", help="K线周期: 1d 或 5m"),
):
    """同步行情数据."""
    if universe:
        n = sync_universe()
        typer.echo(f"股票池: {n} 条")
    syms = symbols or WatchlistManager().all_symbols()
    if not syms:
        syms = ["600519.SH", "000001.SZ"]
    rows = sync_bars(syms, days=days, freq=freq)
    typer.echo(f"K线写入({freq}): {rows} 行")


@app.command("quote")
def quote(symbol: str):
    """查询实时快照."""
    from stocks.providers.chain import ProviderChain

    q = ProviderChain().fetch_quote(symbol)
    typer.echo(q)


watch_app = typer.Typer(help="自选股管理")
app.add_typer(watch_app, name="watch")


@watch_app.command("add")
def watch_add(symbol: str, list_name: str = typer.Option("default", "--list")):
    WatchlistManager().add(symbol, list_name)
    typer.echo(f"已添加 {symbol}")


@watch_app.command("remove")
def watch_remove(symbol: str, list_name: str = typer.Option("default", "--list")):
    WatchlistManager().remove(symbol, list_name)
    typer.echo(f"已移除 {symbol}")


@watch_app.command("list")
def watch_list_cmd(list_name: str = typer.Option("default", "--list")):
    for s in WatchlistManager().get(list_name):
        typer.echo(s)


@watch_app.command("snapshot")
def watch_snapshot():
    from stocks.providers.chain import ProviderChain

    chain = ProviderChain()
    for sym in WatchlistManager().all_symbols():
        try:
            q = chain.fetch_quote(sym)
            typer.echo(f"{q['symbol']} {q.get('name','')} {q['price']} {q['change_pct']:.2f}%")
        except Exception as e:
            typer.echo(f"{sym} 错误: {e}")


@app.command("indicators")
def indicators(symbol: str, days: int = typer.Option(30, "--days", "-d")):
    import pandas as pd

    from stocks.indicators.technical import compute_all

    df = get_db().get_bars(symbol, limit=days)
    ind = compute_all(df)
    typer.echo(ind.tail(10).to_string())


@app.command("screen")
def screen(config: Path = typer.Option(..., "--config", "-c")):
    df = run_screen(config)
    typer.echo(df.to_string() if not df.empty else "无匹配")


@app.command("advise")
def advise(
    symbol: str = typer.Option(None, help="股票代码"),
    watchlist: bool = typer.Option(False, "--watchlist", "-w"),
):
    engine = AdviceEngine()
    syms = WatchlistManager().all_symbols() if watchlist else [symbol]
    if not watchlist and not symbol:
        typer.echo("请指定 symbol 或 --watchlist")
        raise typer.Exit(1)
    for s in syms:
        a = engine.advise(s)
        typer.echo(f"{a['symbol']} {a['rating']} conf={a['confidence']} {a['reasons']}")


@app.command("fundamental")
def fundamental(symbol: str):
    from stocks.fundamental.service import fetch_fundamental

    typer.echo(fetch_fundamental(symbol))


monitor_app = typer.Typer(help="实时监控")
app.add_typer(monitor_app, name="monitor")


@monitor_app.command("start")
def monitor_start():
    import asyncio

    async def _run():
        await get_monitor().start()
        typer.echo("监控已启动（Ctrl+C 停止）")
        while True:
            await asyncio.sleep(3600)

    try:
        asyncio.run(_run())
    except KeyboardInterrupt:
        asyncio.run(get_monitor().stop())


@monitor_app.command("stop")
def monitor_stop():
    typer.echo("请在前台 monitor 进程 Ctrl+C，或通过 API /api/monitor/stop")


backtest_app = typer.Typer(help="策略回测")
app.add_typer(backtest_app, name="backtest")


@backtest_app.command("run")
def backtest_run(
    strategy: str = typer.Option(..., "--strategy", "-s"),
    symbols: str = typer.Option("600519.SH", "--symbols"),
    start: str = typer.Option(None, "--start"),
    end: str = typer.Option(None, "--end"),
    quick: bool = typer.Option(False, "--quick"),
):
    end_d = date.fromisoformat(end) if end else date.today()
    start_d = date.fromisoformat(start) if start else end_d - timedelta(days=365 if not quick else 365)
    path = Path(strategy)
    if path.suffix == ".yaml":
        strat = load_yaml_strategy(path)
    else:
        typer.echo("请使用 yaml 策略")
        raise typer.Exit(1)
    sym = symbols.split(",")[0]
    r = BacktestEngine().run(strat, sym, start_d, end_d)
    typer.echo(r)


@app.command("order")
def order(
    side: str = typer.Argument(...),
    symbol: str = typer.Argument(...),
    qty: int = typer.Option(100, "--qty"),
    dry_run: bool = typer.Option(True, "--dry-run/--live", help="默认模拟"),
):
    if not dry_run:
        typer.echo("实盘未启用")
        raise typer.Exit(1)
    r = MockBroker().place_order(OrderRequest(symbol=symbol, side=side, qty=qty))
    typer.echo(r)


def _web_dir() -> Path:
    return Path(__file__).resolve().parent.parent.parent / "web"


def _ensure_web_built(web_dir: Path) -> None:
    if (web_dir / "dist" / "index.html").exists():
        return
    typer.echo("首次启动：正在构建前端...")
    subprocess.run(["npm", "run", "build"], cwd=web_dir, check=True)


def _wait_frontend_ready(web_dir: Path, timeout_sec: float = 120) -> None:
    index = web_dir / "dist" / "index.html"
    if index.is_file():
        return
    deadline = time.monotonic() + timeout_sec
    while not index.is_file():
        if time.monotonic() > deadline:
            raise typer.Exit("前端构建超时，请检查 web 目录下 npm run build")
        time.sleep(0.25)


@app.command("web")
def web(
    dev: bool = typer.Option(False, "--dev", help="开发模式（前端 watch 构建，仍只开一个端口）"),
    host: str | None = None,
    port: int | None = None,
):
    """启动 Web 服务（API + 前端同一端口）."""
    cfg = load_config()
    h = host or cfg.api_host
    p = port or cfg.api_port
    web_dir = _web_dir()
    _ensure_web_built(web_dir)
    url = f"http://{h}:{p}"
    if dev:
        typer.echo(f"Web: {url}  （--dev：后端热重载 + 前端 watch 构建）")
        fe_proc = subprocess.Popen(["npm", "run", "build:watch"], cwd=web_dir)
        typer.echo("等待前端首次构建完成...")
        _wait_frontend_ready(web_dir)
        api_proc = subprocess.Popen(
            [sys.executable, "-m", "uvicorn", "stocks.api.app:app", "--host", h, "--port", str(p), "--reload"],
        )
        try:
            api_proc.wait()
        except KeyboardInterrupt:
            pass
        finally:
            api_proc.terminate()
            fe_proc.terminate()
    else:
        typer.echo(f"Web: {url}")
        uvicorn.run("stocks.api.app:app", host=h, port=p, reload=False)


if __name__ == "__main__":
    app()
