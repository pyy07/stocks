from __future__ import annotations

import uuid
from datetime import date, datetime

import numpy as np
import pandas as pd

from stocks.config import load_config
from stocks.indicators.technical import compute_all
from stocks.storage.db import get_db
from stocks.strategy.base import Strategy, StrategyContext
from stocks.strategy.yaml_strategy import YamlStrategy


class BacktestEngine:
    def __init__(self) -> None:
        self.cfg = load_config().backtest

    def run(
        self,
        strategy: Strategy,
        symbol: str,
        start: date,
        end: date,
        initial_cash: float = 1_000_000.0,
    ) -> dict:
        db = get_db()
        bars = db.get_bars(symbol, limit=5000)
        if bars.empty:
            return {"error": "no data"}
        bars = bars.copy()
        bars["trade_date"] = pd.to_datetime(bars["trade_date"]).dt.date
        bars = bars[(bars["trade_date"] >= start) & (bars["trade_date"] <= end)].sort_values("trade_date")
        ind = compute_all(bars)
        ctx = StrategyContext(cash=initial_cash)
        trades: list[dict] = []
        equity_rows: list[dict] = []
        bought_today = False

        for i, row in ind.iterrows():
            bar = row.to_dict()
            td = bar["trade_date"]
            if isinstance(td, pd.Timestamp):
                td = td.date()
            pre_close = float(bar["close"])
            limit_up = pre_close * 1.1
            limit_down = pre_close * 0.9

            # 执行昨日 pending 买入 (T+1 开盘)
            if ctx.pending_buys and ctx.position == 0:
                qty = ctx.pending_buys.pop(0)
                open_px = float(bar["open"])
                if open_px < limit_up * 0.999:
                    cost = open_px * qty * (1 + self.cfg.slippage)
                    fee = cost * self.cfg.commission
                    if ctx.cash >= cost + fee:
                        ctx.cash -= cost + fee
                        ctx.position = qty
                        bought_today = True
                        trades.append(
                            {
                                "id": str(uuid.uuid4()),
                                "trade_date": td,
                                "symbol": symbol,
                                "side": "buy",
                                "price": open_px,
                                "qty": qty,
                                "fee": fee,
                            }
                        )

            ctx.available_to_sell = 0 if bought_today else ctx.position
            bought_today = False

            strategy.on_bar(ctx, bar)

            # 卖出信号当日收盘附近
            if ctx.position > 0 and ctx.available_to_sell > 0:
                close_px = float(bar["close"])
                if close_px > limit_down * 1.001 and isinstance(strategy, YamlStrategy) and _match(bar, strategy.exit):
                    qty = ctx.available_to_sell
                    proceeds = close_px * qty * (1 - self.cfg.slippage)
                    fee = proceeds * (self.cfg.commission + self.cfg.stamp_tax)
                    ctx.cash += proceeds - fee
                    trades.append(
                        {
                            "id": str(uuid.uuid4()),
                            "trade_date": td,
                            "symbol": symbol,
                            "side": "sell",
                            "price": close_px,
                            "qty": qty,
                            "fee": fee,
                        }
                    )
                    ctx.position = 0
                    ctx.available_to_sell = 0

            mv = ctx.cash + ctx.position * float(bar["close"])
            equity_rows.append({"trade_date": td, "equity": mv})

        eq_df = pd.DataFrame(equity_rows)
        metrics = _metrics(eq_df, initial_cash)
        run_id = str(uuid.uuid4())
        run = {
            "id": run_id,
            "strategy_name": strategy.name,
            "symbols": [symbol],
            "start_date": start,
            "end_date": end,
            "params": {},
            "metrics": metrics,
            "created_at": datetime.now(),
        }
        db.save_backtest_run(run, eq_df, trades)
        return {"run_id": run_id, "metrics": metrics, "trades": trades}


def _match(bar: dict, rules: list[dict]) -> bool:
    for r in rules:
        field = r["field"]
        op = r.get("op", ">")
        val = r["value"]
        x = bar.get(field)
        if x is None:
            return False
        if op == ">" and not (x > val):
            return False
        if op == "<" and not (x < val):
            return False
    return True


def _metrics(eq: pd.DataFrame, initial: float) -> dict:
    if eq.empty:
        return {}
    ret = eq["equity"].pct_change().dropna()
    total_return = eq["equity"].iloc[-1] / initial - 1
    peak = eq["equity"].cummax()
    dd = (eq["equity"] - peak) / peak
    max_dd = float(dd.min()) if len(dd) else 0.0
    sharpe = float(ret.mean() / ret.std() * np.sqrt(252)) if ret.std() > 0 else 0.0
    return {
        "total_return": round(float(total_return), 4),
        "max_drawdown": round(max_dd, 4),
        "sharpe": round(sharpe, 4),
        "final_equity": round(float(eq["equity"].iloc[-1]), 2),
    }
