from __future__ import annotations

import os
from datetime import date, datetime
from pathlib import Path

import pandas as pd

from stocks.config import load_config
from stocks.fundamental.format import (
    MOOTDX_DATE_FIELDS,
    MOOTDX_MONEY_FIELDS,
    MOOTDX_SHARE_FIELDS,
    format_tdx_date,
    normalize_shares,
    shares_to_display,
    tdx_money_to_display,
)
from stocks.providers.base import FREQ_1D, FREQ_5M, DataProvider
from stocks.universe.session import is_trading_session, tick_trade_date
from stocks.universe.symbols import normalize_symbol, split_symbol

# mootdx 单次分笔上限
TICK_PAGE_SIZE = 800
_TICK_SIDE = {0: "买", 1: "卖", 2: "中性"}

# mootdx K 线 frequency: 0=5分钟 1=15分钟 9=日线
MOOTDX_FREQ = {FREQ_5M: 0, FREQ_1D: 9}
MOOTDX_OFFSET = {FREQ_5M: 800, FREQ_1D: 800}

# mootdx finance 字段中文名（不含行业/省份编码）
MOOTDX_FINANCE_CN = {
    "updated_date": "财报更新日",
    "ipo_date": "上市日期",
    "zongguben": "总股本",
    "liutongguben": "流通股本",
    "zongzichan": "总资产",
    "jingzichan": "净资产",
    "zhuyingshouru": "主营收入",
    "zhuyinglirun": "主营利润",
    "jinglirun": "净利润",
    "meigujingzichan": "每股净资产",
    "jingyingxianjinliu": "经营现金流",
}


def _detect_tdx_dir() -> str | None:
    cfg = load_config()
    if cfg.tdx_dir and Path(cfg.tdx_dir).exists():
        return cfg.tdx_dir
    candidates = [
        Path.home() / ".local/share/tdx",
        Path("/Applications/通达信.app/Contents/MacOS"),
        Path("C:/new_tdx"),
        Path("C:/通达信"),
    ]
    for p in candidates:
        if p.exists():
            return str(p)
    return None


class MootdxProvider(DataProvider):
    name = "mootdx"

    def __init__(self) -> None:
        self._client = None

    def _get_client(self):
        if self._client is not None:
            return self._client
        from mootdx.quotes import Quotes

        tdx = _detect_tdx_dir()
        if tdx:
            os.environ.setdefault("MOOTDX_TDXDIR", tdx)
        self._client = Quotes.factory(market="std")
        return self._client

    def fetch_bars(self, symbol: str, start: datetime, end: datetime, freq: str = FREQ_1D) -> pd.DataFrame:
        if freq not in MOOTDX_FREQ:
            raise ValueError(f"mootdx 不支持周期: {freq}")
        sym = normalize_symbol(symbol)
        code, ex = split_symbol(sym)
        market = 1 if ex == "SH" else 0
        client = self._get_client()
        df = client.bars(
            symbol=code,
            frequency=MOOTDX_FREQ[freq],
            market=market,
            start=0,
            offset=MOOTDX_OFFSET[freq],
        )
        if df is None or df.empty:
            return pd.DataFrame()
        df = df.reset_index(drop=True)
        if "datetime" in df.columns:
            df["trade_date"] = pd.to_datetime(df["datetime"])
        else:
            df["trade_date"] = pd.to_datetime(df.index)
        df = df[(df["trade_date"] >= pd.Timestamp(start)) & (df["trade_date"] <= pd.Timestamp(end))]
        df["symbol"] = sym
        df["freq"] = freq
        df["source"] = self.name
        if "amount" not in df.columns:
            df["amount"] = 0.0
        if "volume" not in df.columns and "vol" in df.columns:
            df["volume"] = df["vol"]
        return df[
            ["symbol", "freq", "trade_date", "open", "high", "low", "close", "volume", "amount", "source"]
        ]

    def fetch_daily_bars(self, symbol: str, start: date, end: date) -> pd.DataFrame:
        start_dt = datetime.combine(start, datetime.min.time())
        end_dt = datetime.combine(end, datetime.max.time())
        df = self.fetch_bars(symbol, start_dt, end_dt, freq=FREQ_1D)
        if not df.empty:
            df["trade_date"] = pd.to_datetime(df["trade_date"]).dt.normalize()
        return df

    def fetch_fundamental(self, symbol: str) -> dict:
        sym = normalize_symbol(symbol)
        code, ex = split_symbol(sym)
        market = 1 if ex == "SH" else 0
        client = self._get_client()
        df = client.finance(symbol=code, market=market)
        if df is None or df.empty:
            raise ValueError(f"mootdx 无基本面: {sym}")
        row = df.iloc[0]

        def _num(key: str) -> float | None:
            v = row.get(key)
            if v is None or (isinstance(v, float) and pd.isna(v)):
                return None
            try:
                return float(v)
            except (TypeError, ValueError):
                return None

        quote = self.fetch_quote(sym)
        price = float(quote.get("price") or 0)
        bvps = _num("meigujingzichan")
        net_profit = _num("jinglirun")
        total_shares = normalize_shares(_num("zongguben") or 0)
        net_assets = _num("jingzichan")

        pb = (price / bvps) if price and bvps else None
        eps = (net_profit / total_shares) if net_profit and total_shares else None
        pe_ttm = (price / eps) if price and eps else None
        roe = (net_profit / net_assets * 100) if net_profit and net_assets else None

        industry_name: str | None = None
        try:
            from stocks.storage.db import get_db

            sec_row = get_db().conn.execute(
                "SELECT industry, name FROM securities WHERE symbol = ?", [sym]
            ).fetchone()
            if sec_row and sec_row[0]:
                industry_name = str(sec_row[0])
        except Exception:
            pass

        summary: list[dict[str, str]] = []
        if industry_name:
            summary.append({"label": "所属行业", "value": industry_name})
        if quote.get("name"):
            summary.append({"label": "证券名称", "value": str(quote["name"])})

        for col, label in MOOTDX_FINANCE_CN.items():
            if col not in row.index:
                continue
            val = row[col]
            if val is None or (isinstance(val, float) and pd.isna(val)):
                continue
            num = float(val.item() if hasattr(val, "item") else val)
            if col in MOOTDX_DATE_FIELDS:
                text = format_tdx_date(int(num))
            elif col in MOOTDX_MONEY_FIELDS:
                text = tdx_money_to_display(num)
            elif col in MOOTDX_SHARE_FIELDS:
                text = shares_to_display(normalize_shares(num))
            elif col == "meigujingzichan":
                text = f"{num:.2f} 元"
            else:
                text = str(num)
            if text:
                summary.append({"label": label, "value": text})

        report_period = format_tdx_date(row.get("updated_date"))

        return {
            "symbol": sym,
            "pe_ttm": round(pe_ttm, 2) if pe_ttm else None,
            "pb": round(pb, 2) if pb else None,
            "roe": round(roe, 2) if roe else None,
            "report_period": report_period,
            "as_of_date": date.today().isoformat(),
            "source": self.name,
            "summary": summary,
        }

    def fetch_ticks(self, symbol: str, limit: int = 200, date: str | None = None) -> dict:
        sym = normalize_symbol(symbol)
        code, _ = split_symbol(sym)
        client = self._get_client()
        now = datetime.now()
        in_session = is_trading_session(now)

        if date:
            trade_d = datetime.strptime(date, "%Y%m%d").date()
            live = False
        else:
            trade_d = tick_trade_date(now)
            live = in_session and trade_d == now.date()

        date_str = trade_d.strftime("%Y%m%d")
        count = min(max(limit, 1), TICK_PAGE_SIZE)

        if live:
            df = client.transaction(symbol=code, start=0, offset=count)
        else:
            df = client.transactions(symbol=code, date=date_str, start=0, offset=count)

        if df is None or df.empty:
            raise ValueError(f"mootdx 无分笔: {sym} {date_str}")

        ticks: list[dict] = []
        for _, row in df.iterrows():
            side_raw = row.get("buyorsell")
            side = _TICK_SIDE.get(int(side_raw), "中性") if side_raw is not None and not pd.isna(side_raw) else "中性"
            vol = row.get("vol", row.get("volume", 0))
            ticks.append(
                {
                    "time": str(row.get("time", "")),
                    "price": float(row["price"]),
                    "volume": int(vol),
                    "num": int(row.get("num", 0) or 0),
                    "side": side,
                }
            )
        # start=0 为靠近收盘的最新一段，倒序后最新在上
        ticks.reverse()

        return {
            "symbol": sym,
            "date": date_str,
            "live": live,
            "in_session": in_session,
            "data": ticks,
            "source": self.name,
            "timestamp": now.isoformat(),
        }

    def fetch_order_book(self, symbol: str) -> dict:
        sym = normalize_symbol(symbol)
        code, ex = split_symbol(sym)
        market = 1 if ex == "SH" else 0
        client = self._get_client()
        df = client.quotes(symbol=[code], market=market)
        if df is None or df.empty:
            raise ValueError(f"mootdx 无盘口: {sym}")
        r = df.iloc[0]
        price = float(r.get("price", 0))

        def _side(prefix: str) -> list[dict[str, float]]:
            rows = []
            for i in range(1, 6):
                p = r.get(f"{prefix}{i}")
                v = r.get(f"{prefix}_vol{i}")
                if p is None or v is None:
                    continue
                rows.append({"level": i, "price": float(p), "volume": float(v)})
            return rows

        bids = _side("bid")
        asks = _side("ask")
        if not bids and not asks:
            raise ValueError(f"mootdx 盘口为空: {sym}")

        return {
            "symbol": sym,
            "price": price,
            "bids": bids,
            "asks": asks,
            "stats": {
                "外盘": float(r.get("b_vol", 0) or 0),
                "内盘": float(r.get("s_vol", 0) or 0),
                "总手": float(r.get("vol", r.get("volume", 0)) or 0),
                "额": float(r.get("amount", 0) or 0),
            },
            "source": self.name,
            "timestamp": datetime.now().isoformat(),
        }

    def fetch_quote(self, symbol: str) -> dict:
        sym = normalize_symbol(symbol)
        code, ex = split_symbol(sym)
        market = 1 if ex == "SH" else 0
        client = self._get_client()
        df = client.quotes(symbol=[code], market=market)
        if df is None or df.empty:
            raise ValueError(f"mootdx 无行情: {sym}")
        r = df.iloc[0]
        price = float(r.get("price", r.get("最新", 0)))
        last_close = float(r.get("last_close", r.get("昨收", price)))
        change_pct = (price - last_close) / last_close * 100 if last_close else 0.0
        return {
            "symbol": sym,
            "name": str(r.get("name", code)),
            "price": price,
            "change_pct": change_pct,
            "open": float(r.get("open", 0)),
            "high": float(r.get("high", 0)),
            "low": float(r.get("low", 0)),
            "volume": float(r.get("volume", r.get("vol", 0))),
            "amount": float(r.get("amount", 0)),
            "source": self.name,
            "timestamp": datetime.now().isoformat(),
        }
