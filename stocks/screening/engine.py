from __future__ import annotations

from pathlib import Path

import pandas as pd
import yaml

from stocks.indicators.technical import compute_all
from stocks.storage.db import get_db


def load_rules(path: Path) -> dict:
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def _eval_row(row: pd.Series, rules: list[dict]) -> bool:
    for r in rules:
        field = r["field"]
        op = r.get("op", ">")
        val = r["value"]
        if field not in row.index or pd.isna(row[field]):
            return False
        x = row[field]
        if op == ">" and not (x > val):
            return False
        if op == ">=" and not (x >= val):
            return False
        if op == "<" and not (x < val):
            return False
        if op == "<=" and not (x <= val):
            return False
        if op == "==" and not (x == val):
            return False
    return True


def run_screen(config_path: Path, limit: int = 200) -> pd.DataFrame:
    cfg = load_rules(config_path)
    rules = cfg.get("rules", [])
    exclude_st = cfg.get("exclude_st", True)
    db = get_db()
    sec = db.list_securities(limit=5000)
    if sec.empty:
        return pd.DataFrame()
    hits = []
    for sym in sec["symbol"].tolist()[:limit]:
        if exclude_st:
            row_sec = sec[sec["symbol"] == sym]
            if not row_sec.empty and row_sec.iloc[0].get("is_st"):
                continue
        bars = db.get_bars(sym, limit=120)
        if len(bars) < 30:
            continue
        ind = compute_all(bars)
        last = ind.iloc[-1]
        if _eval_row(last, rules):
            hits.append({"symbol": sym, "close": last["close"], "ma20": last.get("ma20"), "rsi14": last.get("rsi14")})
    return pd.DataFrame(hits)
