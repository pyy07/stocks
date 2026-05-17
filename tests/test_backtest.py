from datetime import date

import pandas as pd

from stocks.backtest.engine import _metrics


def test_metrics():
    eq = pd.DataFrame({"equity": [1_000_000, 1_010_000, 1_005_000]})
    m = _metrics(eq, 1_000_000)
    assert "total_return" in m
    assert "max_drawdown" in m
