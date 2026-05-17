from __future__ import annotations

import json
from datetime import date, datetime
from pathlib import Path
from typing import Any

import duckdb
import pandas as pd

from stocks.config import AppConfig, load_config

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS securities (
    symbol VARCHAR PRIMARY KEY,
    code VARCHAR,
    name VARCHAR,
    exchange VARCHAR,
    is_st BOOLEAN DEFAULT FALSE,
    industry VARCHAR,
    list_status VARCHAR DEFAULT 'L',
    updated_at TIMESTAMP
);

CREATE TABLE IF NOT EXISTS bars (
    symbol VARCHAR,
    freq VARCHAR,
    trade_date TIMESTAMP,
    open DOUBLE,
    high DOUBLE,
    low DOUBLE,
    close DOUBLE,
    volume BIGINT,
    amount DOUBLE,
    source VARCHAR,
    PRIMARY KEY (symbol, freq, trade_date)
);

CREATE TABLE IF NOT EXISTS events (
    id VARCHAR PRIMARY KEY,
    event_type VARCHAR,
    symbol VARCHAR,
    payload JSON,
    ts TIMESTAMP
);

CREATE TABLE IF NOT EXISTS advice_log (
    id VARCHAR PRIMARY KEY,
    symbol VARCHAR,
    rating VARCHAR,
    confidence DOUBLE,
    reasons JSON,
    risks JSON,
    trigger_event_id VARCHAR,
    ts TIMESTAMP
);

CREATE TABLE IF NOT EXISTS news_items (
    id VARCHAR PRIMARY KEY,
    symbol VARCHAR,
    title VARCHAR,
    url VARCHAR,
    published_at TIMESTAMP,
    created_at TIMESTAMP
);

CREATE TABLE IF NOT EXISTS backtest_runs (
    id VARCHAR PRIMARY KEY,
    strategy_name VARCHAR,
    symbols JSON,
    start_date DATE,
    end_date DATE,
    params JSON,
    metrics JSON,
    created_at TIMESTAMP
);

CREATE TABLE IF NOT EXISTS backtest_equity (
    run_id VARCHAR,
    trade_date TIMESTAMP,
    equity DOUBLE,
    PRIMARY KEY (run_id, trade_date)
);

CREATE TABLE IF NOT EXISTS backtest_trades (
    id VARCHAR PRIMARY KEY,
    run_id VARCHAR,
    trade_date TIMESTAMP,
    symbol VARCHAR,
    side VARCHAR,
    price DOUBLE,
    qty INTEGER,
    fee DOUBLE
);

CREATE TABLE IF NOT EXISTS orders (
    id VARCHAR PRIMARY KEY,
    symbol VARCHAR,
    side VARCHAR,
    qty INTEGER,
    price_type VARCHAR,
    status VARCHAR,
    is_simulated BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP
);
"""


def _connect_duckdb(path: Path) -> duckdb.DuckDBPyConnection:
    try:
        return duckdb.connect(str(path))
    except duckdb.IOException as e:
        msg = str(e)
        if "lock" in msg.lower() or "Conflicting" in msg:
            hint = (
                f"DuckDB 文件被其他进程占用: {path}\n"
                "常见原因：已运行 `stocks web` / uvicorn。\n"
                "请先停止 Web 服务后再执行写入类命令（init-db、sync 等）。\n"
                "查看占用: lsof ~/.stocks/stocks.duckdb"
            )
            if "PID" in msg:
                hint += f"\n详情: {msg}"
            raise RuntimeError(hint) from e
        raise


class Database:
    def __init__(self, config: AppConfig | None = None):
        self.config = config or load_config()
        self.path = self.config.db_path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = _connect_duckdb(self.path)

    @property
    def conn(self) -> duckdb.DuckDBPyConnection:
        return self._conn

    def init_schema(self) -> None:
        for stmt in SCHEMA_SQL.strip().split(";"):
            s = stmt.strip()
            if s:
                self._conn.execute(s)
        self._migrate_bars_trade_date_to_timestamp()

    def _migrate_bars_trade_date_to_timestamp(self) -> None:
        """旧库 bars.trade_date 若为 DATE，5 分钟线会撞主键，需迁移为 TIMESTAMP。"""
        tables = {r[0] for r in self._conn.execute("SHOW TABLES").fetchall()}
        if "bars" not in tables and "bars_migrated" in tables:
            self._conn.execute("ALTER TABLE bars_migrated RENAME TO bars")
            return
        if "bars" not in tables:
            return
        row = self._conn.execute(
            """
            SELECT data_type FROM information_schema.columns
            WHERE table_schema = 'main' AND table_name = 'bars' AND column_name = 'trade_date'
            """
        ).fetchone()
        if not row:
            return
        dtype = str(row[0]).upper()
        if "TIMESTAMP" in dtype:
            self._conn.execute("DROP TABLE IF EXISTS bars_migrated")
            return
        # DATE 列无法区分同日多根 5 分钟 K 线，丢弃后重建表结构
        self._conn.execute("DELETE FROM bars WHERE freq = '5m'")
        self._conn.execute("DROP TABLE IF EXISTS bars_migrated")
        self._conn.execute(
            """
            CREATE TABLE bars_migrated (
                symbol VARCHAR,
                freq VARCHAR,
                trade_date TIMESTAMP,
                open DOUBLE,
                high DOUBLE,
                low DOUBLE,
                close DOUBLE,
                volume BIGINT,
                amount DOUBLE,
                source VARCHAR,
                PRIMARY KEY (symbol, freq, trade_date)
            )
            """
        )
        self._conn.execute(
            """
            INSERT INTO bars_migrated
            SELECT symbol, freq, CAST(trade_date AS TIMESTAMP),
                   open, high, low, close, volume, amount, source
            FROM bars
            """
        )
        self._conn.execute("DROP TABLE bars")
        self._conn.execute("ALTER TABLE bars_migrated RENAME TO bars")

    def close(self) -> None:
        self._conn.close()

    def upsert_bars(self, df: pd.DataFrame) -> int:
        if df.empty:
            return 0
        self._migrate_bars_trade_date_to_timestamp()
        df = df.copy()
        df["trade_date"] = pd.to_datetime(df["trade_date"])
        df = df.drop_duplicates(subset=["symbol", "freq", "trade_date"], keep="last")
        self._conn.register("_bars_tmp", df)
        self._conn.execute(
            """
            INSERT INTO bars SELECT * FROM _bars_tmp
            ON CONFLICT (symbol, freq, trade_date) DO UPDATE SET
                open=excluded.open, high=excluded.high, low=excluded.low,
                close=excluded.close, volume=excluded.volume, amount=excluded.amount,
                source=excluded.source
            """
        )
        return len(df)

    def get_bars(
        self, symbol: str, freq: str = "1d", limit: int = 120, start: date | None = None, end: date | None = None
    ) -> pd.DataFrame:
        q = "SELECT * FROM bars WHERE symbol=? AND freq=?"
        params: list[Any] = [symbol, freq]
        if start:
            q += " AND trade_date>=?"
            params.append(start)
        if end:
            q += " AND trade_date<=?"
            params.append(end)
        q += " ORDER BY trade_date DESC LIMIT ?"
        params.append(limit)
        return self._conn.execute(q, params).df().sort_values("trade_date")

    def last_bar_date(self, symbol: str, freq: str = "1d") -> date | None:
        ts = self.last_bar_time(symbol, freq)
        if ts is None:
            return None
        if isinstance(ts, datetime):
            return ts.date()
        return pd.Timestamp(ts).date()

    def last_bar_time(self, symbol: str, freq: str = "1d") -> datetime | None:
        row = self._conn.execute(
            "SELECT max(trade_date) FROM bars WHERE symbol=? AND freq=?",
            [symbol, freq],
        ).fetchone()
        if not row or row[0] is None:
            return None
        ts = row[0]
        if isinstance(ts, datetime):
            return ts
        return pd.Timestamp(ts).to_pydatetime()

    def upsert_securities(self, rows: list[dict[str, Any]]) -> None:
        if not rows:
            return
        df = pd.DataFrame(rows)
        self._conn.register("_sec_tmp", df)
        self._conn.execute(
            """
            INSERT INTO securities SELECT * FROM _sec_tmp
            ON CONFLICT (symbol) DO UPDATE SET
                name=excluded.name, is_st=excluded.is_st,
                industry=excluded.industry, updated_at=excluded.updated_at
            """
        )

    def list_securities(self, limit: int = 10000) -> pd.DataFrame:
        return self._conn.execute("SELECT * FROM securities LIMIT ?", [limit]).df()

    ALLOWED_TABLES = frozenset(
        {
            "bars",
            "securities",
            "events",
            "advice_log",
            "news_items",
            "backtest_runs",
            "backtest_equity",
            "backtest_trades",
            "orders",
        }
    )

    def list_tables_meta(self) -> list[dict[str, Any]]:
        rows = []
        for table in sorted(self.ALLOWED_TABLES):
            try:
                cnt = self._conn.execute(f"SELECT count(*) FROM {table}").fetchone()[0]
            except Exception:
                cnt = 0
            rows.append({"name": table, "row_count": int(cnt)})
        return rows

    def bars_freq_counts(self) -> dict[str, int]:
        try:
            df = self._conn.execute("SELECT freq, count(*) AS cnt FROM bars GROUP BY freq").df()
        except Exception:
            return {}
        return {str(r["freq"]): int(r["cnt"]) for _, r in df.iterrows()}

    def query_table(
        self,
        table: str,
        limit: int = 100,
        offset: int = 0,
        symbol: str | None = None,
        freq: str | None = None,
    ) -> dict[str, Any]:
        if table not in self.ALLOWED_TABLES:
            raise ValueError(f"不允许查询表: {table}")
        limit = min(max(limit, 1), 500)
        offset = max(offset, 0)
        where: list[str] = []
        params: list[Any] = []
        if symbol and table in ("bars", "securities", "events", "advice_log", "news_items", "backtest_trades", "orders"):
            where.append("symbol = ?")
            params.append(symbol)
        if freq and table == "bars":
            where.append("freq = ?")
            params.append(freq)
        wsql = f" WHERE {' AND '.join(where)}" if where else ""
        total = self._conn.execute(f"SELECT count(*) FROM {table}{wsql}", params).fetchone()[0]
        order = " ORDER BY trade_date DESC" if table == "bars" else ""
        if table == "events":
            order = " ORDER BY ts DESC"
        if table in ("advice_log", "orders", "backtest_runs", "news_items"):
            order = " ORDER BY ts DESC" if table != "backtest_runs" else " ORDER BY created_at DESC"
        if table == "backtest_equity":
            order = " ORDER BY trade_date DESC"
        if table == "backtest_trades":
            order = " ORDER BY trade_date DESC"
        q = f"SELECT * FROM {table}{wsql}{order} LIMIT ? OFFSET ?"
        params.extend([limit, offset])
        df = self._conn.execute(q, params).df()
        return {"total": int(total), "limit": limit, "offset": offset, "rows": _df_to_records(df)}

    def symbol_summary(self, symbol: str) -> dict[str, Any]:
        sec_df = self._conn.execute("SELECT * FROM securities WHERE symbol=?", [symbol]).df()
        sec_dict = sec_df.iloc[0].to_dict() if not sec_df.empty else None
        bar_1d = self._conn.execute(
            """
            SELECT count(*) AS cnt, min(trade_date) AS first_d, max(trade_date) AS last_d
            FROM bars WHERE symbol=? AND freq='1d'
            """,
            [symbol],
        ).fetchone()
        bar_5m = self._conn.execute(
            """
            SELECT count(*) AS cnt, min(trade_date) AS first_d, max(trade_date) AS last_d
            FROM bars WHERE symbol=? AND freq='5m'
            """,
            [symbol],
        ).fetchone()
        bar_row = bar_1d
        advice_cnt = self._conn.execute(
            "SELECT count(*) FROM advice_log WHERE symbol=?", [symbol]
        ).fetchone()[0]
        event_cnt = self._conn.execute(
            "SELECT count(*) FROM events WHERE symbol=?", [symbol]
        ).fetchone()[0]
        return {
            "symbol": symbol,
            "in_securities": sec_dict is not None,
            "security": sec_dict,
            "bars_daily_count": int(bar_1d[0]) if bar_1d else 0,
            "bars_first_date": str(bar_1d[1]) if bar_1d and bar_1d[1] else None,
            "bars_last_date": str(bar_1d[2]) if bar_1d and bar_1d[2] else None,
            "bars_5m_count": int(bar_5m[0]) if bar_5m else 0,
            "bars_5m_first": str(bar_5m[1]) if bar_5m and bar_5m[1] else None,
            "bars_5m_last": str(bar_5m[2]) if bar_5m and bar_5m[2] else None,
            "advice_count": int(advice_cnt),
            "event_count": int(event_cnt),
        }

    def insert_event(self, event_id: str, event_type: str, symbol: str | None, payload: dict, ts: datetime) -> None:
        self._conn.execute(
            "INSERT OR REPLACE INTO events VALUES (?,?,?,?,?)",
            [event_id, event_type, symbol, json.dumps(payload, ensure_ascii=False), ts],
        )

    def list_events(self, symbol: str | None = None, limit: int = 50) -> list[dict]:
        if symbol:
            df = self._conn.execute(
                "SELECT * FROM events WHERE symbol=? OR symbol IS NULL ORDER BY ts DESC LIMIT ?",
                [symbol, limit],
            ).df()
        else:
            df = self._conn.execute("SELECT * FROM events ORDER BY ts DESC LIMIT ?", [limit]).df()
        return [_normalize_event_row(r.to_dict()) for _, r in df.iterrows()]

    def insert_advice(self, row: dict[str, Any]) -> None:
        self._conn.execute(
            """
            INSERT OR REPLACE INTO advice_log
            (id, symbol, rating, confidence, reasons, risks, trigger_event_id, ts)
            VALUES (?,?,?,?,?,?,?,?)
            """,
            [
                row["id"],
                row["symbol"],
                row["rating"],
                row["confidence"],
                json.dumps(row["reasons"], ensure_ascii=False),
                json.dumps(row.get("risks", []), ensure_ascii=False),
                row.get("trigger_event_id"),
                row["ts"],
            ],
        )

    def list_advice(self, symbol: str | None = None, limit: int = 50) -> list[dict]:
        if symbol:
            df = self._conn.execute(
                "SELECT * FROM advice_log WHERE symbol=? ORDER BY ts DESC LIMIT ?", [symbol, limit]
            ).df()
        else:
            df = self._conn.execute("SELECT * FROM advice_log ORDER BY ts DESC LIMIT ?", [limit]).df()
        return [_normalize_advice_row(r.to_dict()) for _, r in df.iterrows()]

    def save_backtest_run(self, run: dict, equity_df: pd.DataFrame, trades: list[dict]) -> None:
        import json as js

        self._conn.execute(
            """
            INSERT OR REPLACE INTO backtest_runs VALUES (?,?,?,?,?,?,?,?)
            """,
            [
                run["id"],
                run["strategy_name"],
                js.dumps(run["symbols"]),
                run["start_date"],
                run["end_date"],
                js.dumps(run.get("params", {})),
                js.dumps(run["metrics"]),
                run["created_at"],
            ],
        )
        if not equity_df.empty:
            equity_df = equity_df.copy()
            equity_df["run_id"] = run["id"]
            self._conn.register("_eq", equity_df[["run_id", "trade_date", "equity"]])
            self._conn.execute("DELETE FROM backtest_equity WHERE run_id=?", [run["id"]])
            self._conn.execute("INSERT INTO backtest_equity SELECT * FROM _eq")
        for t in trades:
            self._conn.execute(
                """
                INSERT OR REPLACE INTO backtest_trades VALUES (?,?,?,?,?,?,?,?)
                """,
                [
                    t["id"],
                    run["id"],
                    t["trade_date"],
                    t["symbol"],
                    t["side"],
                    t["price"],
                    t["qty"],
                    t["fee"],
                ],
            )

    def get_backtest_run(self, run_id: str) -> dict | None:
        import json as js

        row = self._conn.execute("SELECT * FROM backtest_runs WHERE id=?", [run_id]).fetchone()
        if not row:
            return None
        cols = [d[0] for d in self._conn.description]
        d = dict(zip(cols, row))
        d["symbols"] = js.loads(d["symbols"])
        d["params"] = js.loads(d["params"]) if d["params"] else {}
        d["metrics"] = js.loads(d["metrics"])
        d["equity"] = self._conn.execute(
            "SELECT trade_date, equity FROM backtest_equity WHERE run_id=? ORDER BY trade_date",
            [run_id],
        ).df().to_dict("records")
        d["trades"] = self._conn.execute(
            "SELECT * FROM backtest_trades WHERE run_id=? ORDER BY trade_date", [run_id]
        ).df().to_dict("records")
        return d


def _normalize_advice_row(d: dict[str, Any]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for k, v in d.items():
        if v is None or (isinstance(v, float) and pd.isna(v)):
            out[k] = None
        elif hasattr(v, "isoformat"):
            out[k] = v.isoformat()
        elif hasattr(v, "item"):
            out[k] = v.item()
        else:
            out[k] = v
    reasons = out.get("reasons")
    if isinstance(reasons, str) and reasons:
        out["reasons"] = json.loads(reasons)
    risks = out.get("risks")
    if isinstance(risks, str) and risks:
        out["risks"] = json.loads(risks)
    return out


def _normalize_event_row(d: dict[str, Any]) -> dict[str, Any]:
    out = _normalize_advice_row(d)
    payload = out.get("payload")
    if isinstance(payload, str) and payload:
        try:
            out["payload"] = json.loads(payload)
        except json.JSONDecodeError:
            pass
    return out


def _sanitize_value(v: Any) -> Any:
    if v is None:
        return None
    if isinstance(v, float) and pd.isna(v):
        return None
    if hasattr(v, "isoformat"):
        return v.isoformat()
    if hasattr(v, "item"):
        return v.item()
    return v


def _df_to_records(df: pd.DataFrame) -> list[dict]:
    if df.empty:
        return []
    records = []
    for _, row in df.iterrows():
        records.append({k: _sanitize_value(v) for k, v in row.to_dict().items()})
    return records


_db: Database | None = None


def reset_db() -> None:
    """释放全局连接（CLI 短命令结束后可调用）."""
    global _db
    if _db is not None:
        _db.close()
        _db = None


def get_db() -> Database:
    global _db
    if _db is None:
        _db = Database()
        _db.init_schema()
    return _db
