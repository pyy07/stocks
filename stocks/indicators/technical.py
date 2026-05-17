from __future__ import annotations

import numpy as np
import pandas as pd


def ma(series: pd.Series, window: int) -> pd.Series:
    return series.rolling(window).mean()


def ema(series: pd.Series, span: int) -> pd.Series:
    return series.ewm(span=span, adjust=False).mean()


def macd(close: pd.Series, fast: int = 12, slow: int = 26, signal: int = 9) -> pd.DataFrame:
    dif = ema(close, fast) - ema(close, slow)
    dea = ema(dif, signal)
    hist = 2 * (dif - dea)
    return pd.DataFrame({"dif": dif, "dea": dea, "macd": hist})


def rsi(close: pd.Series, period: int = 14) -> pd.Series:
    delta = close.diff()
    gain = delta.clip(lower=0).rolling(period).mean()
    loss = (-delta.clip(upper=0)).rolling(period).mean()
    rs = gain / loss.replace(0, np.nan)
    return 100 - (100 / (1 + rs))


def kdj(high: pd.Series, low: pd.Series, close: pd.Series, n: int = 9) -> pd.DataFrame:
    low_n = low.rolling(n).min()
    high_n = high.rolling(n).max()
    rsv = (close - low_n) / (high_n - low_n).replace(0, np.nan) * 100
    k = rsv.ewm(com=2, adjust=False).mean()
    d = k.ewm(com=2, adjust=False).mean()
    j = 3 * k - 2 * d
    return pd.DataFrame({"k": k, "d": d, "j": j})


def boll(close: pd.Series, window: int = 20, num_std: float = 2.0) -> pd.DataFrame:
    mid = ma(close, window)
    std = close.rolling(window).std()
    return pd.DataFrame({"boll_mid": mid, "boll_up": mid + num_std * std, "boll_low": mid - num_std * std})


def compute_all(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    c = out["close"]
    out["ma5"] = ma(c, 5)
    out["ma20"] = ma(c, 20)
    out["ma60"] = ma(c, 60)
    m = macd(c)
    out = pd.concat([out, m], axis=1)
    out["rsi14"] = rsi(c, 14)
    k = kdj(out["high"], out["low"], c)
    out = pd.concat([out, k], axis=1)
    b = boll(c)
    out = pd.concat([out, b], axis=1)
    return out


def detect_signals(df: pd.DataFrame) -> list[str]:
    signals: list[str] = []
    if len(df) < 2:
        return signals
    last, prev = df.iloc[-1], df.iloc[-2]
    if pd.notna(last.get("dif")) and pd.notna(prev.get("dif")):
        if prev["dif"] <= prev["dea"] and last["dif"] > last["dea"]:
            signals.append("macd_golden_cross")
    if pd.notna(last.get("rsi14")):
        if last["rsi14"] > 70:
            signals.append("rsi_overbought")
        elif last["rsi14"] < 30:
            signals.append("rsi_oversold")
    if pd.notna(last.get("close")) and pd.notna(last.get("ma20")):
        if last["close"] > last["ma20"]:
            signals.append("above_ma20")
    return signals
