import pandas as pd

from stocks.indicators.technical import compute_all, macd, rsi


def test_indicators():
    n = 80
    df = pd.DataFrame(
        {
            "open": range(n),
            "high": range(1, n + 1),
            "low": range(n),
            "close": [10 + i * 0.1 for i in range(n)],
            "volume": [1000] * n,
        }
    )
    out = compute_all(df)
    assert "ma20" in out.columns
    assert "rsi14" in out.columns
    assert len(macd(df["close"])) == n
