from __future__ import annotations

from datetime import date, datetime, timedelta

import akshare as ak
import pandas as pd

from stocks.providers.base import FREQ_1D, FREQ_5M, DataProvider
from stocks.universe.symbols import normalize_symbol, split_symbol

AK_PERIOD = {FREQ_5M: "5", FREQ_1D: "daily"}


class AkShareProvider(DataProvider):
    name = "akshare"

    def fetch_bars(self, symbol: str, start: datetime, end: datetime, freq: str = FREQ_1D) -> pd.DataFrame:
        sym = normalize_symbol(symbol)
        code, _ = split_symbol(sym)
        if freq == FREQ_1D:
            df = ak.stock_zh_a_hist(
                symbol=code,
                period="daily",
                start_date=start.strftime("%Y%m%d"),
                end_date=end.strftime("%Y%m%d"),
                adjust="qfq",
            )
            if df is None or df.empty:
                return pd.DataFrame()
            df = df.rename(
                columns={
                    "日期": "trade_date",
                    "开盘": "open",
                    "收盘": "close",
                    "最高": "high",
                    "最低": "low",
                    "成交量": "volume",
                    "成交额": "amount",
                }
            )
            df["trade_date"] = pd.to_datetime(df["trade_date"])
        elif freq == FREQ_5M:
            df = ak.stock_zh_a_hist_min_em(
                symbol=code,
                start_date=start.strftime("%Y-%m-%d %H:%M:%S"),
                end_date=end.strftime("%Y-%m-%d %H:%M:%S"),
                period="5",
                adjust="qfq",
            )
            if df is None or df.empty:
                return pd.DataFrame()
            df = df.rename(
                columns={
                    "时间": "trade_date",
                    "开盘": "open",
                    "收盘": "close",
                    "最高": "high",
                    "最低": "low",
                    "成交量": "volume",
                    "成交额": "amount",
                }
            )
            df["trade_date"] = pd.to_datetime(df["trade_date"])
        else:
            raise ValueError(f"akshare 不支持周期: {freq}")
        df["symbol"] = sym
        df["freq"] = freq
        df["source"] = self.name
        return df[
            ["symbol", "freq", "trade_date", "open", "high", "low", "close", "volume", "amount", "source"]
        ]

    def fetch_daily_bars(self, symbol: str, start: date, end: date) -> pd.DataFrame:
        start_dt = datetime.combine(start, datetime.min.time())
        end_dt = datetime.combine(end, datetime.max.time())
        return self.fetch_bars(symbol, start_dt, end_dt, freq=FREQ_1D)

    def fetch_quote(self, symbol: str) -> dict:
        sym = normalize_symbol(symbol)
        code, _ = split_symbol(sym)
        df = ak.stock_zh_a_spot_em()
        row = df[df["代码"] == code]
        if row.empty:
            raise ValueError(f"未找到行情: {sym}")
        r = row.iloc[0]
        return {
            "symbol": sym,
            "name": str(r.get("名称", "")),
            "price": float(r["最新价"]),
            "change_pct": float(r["涨跌幅"]),
            "open": float(r["今开"]),
            "high": float(r["最高"]),
            "low": float(r["最低"]),
            "volume": float(r["成交量"]),
            "amount": float(r.get("成交额", 0) or 0),
            "source": self.name,
            "timestamp": datetime.now().isoformat(),
        }

    def fetch_stock_list(self) -> pd.DataFrame:
        df = ak.stock_info_a_code_name()
        rows = []
        for _, r in df.iterrows():
            code = str(r["code"]).zfill(6)
            try:
                sym = normalize_symbol(code)
            except ValueError:
                continue
            _, ex = split_symbol(sym)
            rows.append(
                {
                    "symbol": sym,
                    "code": code,
                    "name": str(r["name"]),
                    "exchange": ex,
                    "is_st": "ST" in str(r["name"]).upper(),
                    "industry": None,
                    "list_status": "L",
                    "updated_at": datetime.now(),
                }
            )
        return pd.DataFrame(rows)

    def fetch_fundamental(self, symbol: str) -> dict:
        sym = normalize_symbol(symbol)
        code, _ = split_symbol(sym)
        try:
            df = ak.stock_individual_info_em(symbol=code)
            info = {str(r["item"]): r["value"] for _, r in df.iterrows()}
        except Exception:
            info = {}
        return {
            "symbol": sym,
            "pe_ttm": _float(info.get("市盈率-动态")),
            "pb": _float(info.get("市净率")),
            "roe": None,
            "report_period": None,
            "as_of_date": date.today().isoformat(),
            "source": self.name,
            "raw": info,
        }

    def fetch_order_book(self, symbol: str) -> dict:
        from stocks.news.service import _without_proxy

        sym = normalize_symbol(symbol)
        code, _ = split_symbol(sym)
        try:
            with _without_proxy():
                df = ak.stock_bid_ask_em(symbol=code)
        except Exception:
            raise ValueError(f"akshare 无盘口: {sym}") from None
        if df is None or df.empty:
            raise ValueError(f"akshare 盘口为空: {sym}")
        kv = {str(r["item"]): r["value"] for _, r in df.iterrows()}

        def _levels(side: str) -> list[dict[str, float]]:
            rows = []
            for i in range(1, 6):
                price = kv.get(f"{side}_{i}")
                vol = kv.get(f"{side}_{i}_vol")
                if price is None or vol is None:
                    continue
                rows.append({"level": i, "price": float(price), "volume": float(vol)})
            return rows

        bids = _levels("buy")
        asks = _levels("sell")
        price = float(kv.get("最新", 0) or 0)
        return {
            "symbol": sym,
            "price": price,
            "bids": bids,
            "asks": asks,
            "stats": {
                "量比": kv.get("量比"),
                "换手": kv.get("换手"),
                "外盘": kv.get("外盘"),
                "内盘": kv.get("内盘"),
                "涨停": kv.get("涨停"),
                "跌停": kv.get("跌停"),
            },
            "source": self.name,
            "timestamp": datetime.now().isoformat(),
        }

    def fetch_news(self, symbol: str, limit: int = 10) -> list[dict]:
        sym = normalize_symbol(symbol)
        code, _ = split_symbol(sym)
        try:
            df = ak.stock_news_em(symbol=code)
        except Exception:
            return []
        if df is None or df.empty:
            return []
        out = []
        for _, r in df.head(limit).iterrows():
            summary = str(r.get("新闻内容", "") or "").strip()
            if len(summary) > 160:
                summary = summary[:160] + "…"
            out.append(
                {
                    "symbol": sym,
                    "title": str(r.get("新闻标题", r.get("title", ""))),
                    "url": str(r.get("新闻链接", r.get("url", ""))),
                    "published_at": str(r.get("发布时间", "")),
                    "source": str(r.get("文章来源", "") or ""),
                    "summary": summary,
                }
            )
        return out

    def fetch_research_reports(self, symbol: str, limit: int = 20) -> list[dict]:
        """东方财富个股研报（仅拉取最近一页，避免全量分页过慢）."""
        import datetime as dt

        import requests

        sym = normalize_symbol(symbol)
        code, _ = split_symbol(sym)
        url = "https://reportapi.eastmoney.com/report/list"
        year = dt.datetime.now().year
        params = {
            "industryCode": "*",
            "pageSize": str(max(limit, 20)),
            "industry": "*",
            "rating": "*",
            "ratingChange": "*",
            "beginTime": f"{year - 2}-01-01",
            "endTime": f"{year + 1}-01-01",
            "pageNo": "1",
            "fields": "",
            "qType": "0",
            "orgCode": "",
            "code": code,
            "rcode": "",
            "p": "1",
            "pageNum": "1",
            "pageNumber": "1",
        }
        try:
            session = requests.Session()
            session.trust_env = False
            r = session.get(url, params=params, timeout=15)
            r.raise_for_status()
            rows = r.json().get("data") or []
        except Exception:
            return []
        out = []
        for row in rows[:limit]:
            info_code = row.get("infoCode") or ""
            pub = row.get("publishDate")
            if hasattr(pub, "isoformat"):
                published_at = str(pub)[:10]
            elif pub:
                published_at = str(pub)[:10]
            else:
                published_at = ""
            pdf_url = f"https://pdf.dfcfw.com/pdf/H3_{info_code}_1.pdf" if info_code else ""
            out.append(
                {
                    "symbol": sym,
                    "title": str(row.get("title") or ""),
                    "url": pdf_url,
                    "published_at": published_at,
                    "source": str(row.get("orgSName") or row.get("orgName") or ""),
                    "rating": str(row.get("emRatingName") or row.get("sRatingName") or row.get("rating") or ""),
                    "summary": "",
                }
            )
        return out


def _float(v) -> float | None:
    if v is None:
        return None
    try:
        return float(str(v).replace("%", ""))
    except ValueError:
        return None
