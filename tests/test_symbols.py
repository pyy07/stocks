from stocks.universe.symbols import normalize_symbol


def test_normalize():
    assert normalize_symbol("600519") == "600519.SH"
    assert normalize_symbol("600519.SH") == "600519.SH"
    assert normalize_symbol("000001.SZ") == "000001.SZ"
