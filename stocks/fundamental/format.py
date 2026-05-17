from __future__ import annotations

# 通达信财务接口中金额类字段已 *10000，展示前需还原为「元」
MOOTDX_MONEY_FIELDS = frozenset(
    {
        "zongzichan",
        "liudongzichan",
        "gudingzichan",
        "wuxingzichan",
        "liudongfuzhai",
        "changqifuzhai",
        "zibengongjijin",
        "jingzichan",
        "zhuyingshouru",
        "zhuyinglirun",
        "yingshouzhangkuan",
        "yingyelirun",
        "touzishouyu",
        "jingyingxianjinliu",
        "zongxianjinliu",
        "cunhuo",
        "lirunzonghe",
        "shuihoulirun",
        "jinglirun",
        "weifenpeilirun",
    }
)

MOOTDX_SHARE_FIELDS = frozenset({"zongguben", "liutongguben"})

MOOTDX_DATE_FIELDS = frozenset({"updated_date", "ipo_date"})


def format_tdx_date(v: object) -> str | None:
    if v is None:
        return None
    s = str(int(v)) if isinstance(v, (int, float)) else str(v).strip()
    if len(s) == 8 and s.isdigit():
        return f"{s[0:4]}-{s[4:6]}-{s[6:8]}"
    return s or None


def tdx_money_to_display(raw: float) -> str:
    """通达信金额字段（已 *10000）按亿元展示."""
    yi = raw / 1e9
    if abs(yi) >= 10000:
        return f"{yi / 10000:.2f} 万亿元"
    return f"{yi:.2f} 亿元"


def shares_to_display(v: float) -> str:
    if v >= 1e8:
        return f"{v / 1e8:.2f} 亿股"
    if v >= 1e4:
        return f"{v / 1e4:.2f} 万股"
    return f"{v:.0f} 股"


def normalize_shares(raw: float) -> float:
    """股本字段单位已是「股」."""
    return raw
