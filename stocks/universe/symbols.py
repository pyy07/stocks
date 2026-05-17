from __future__ import annotations

import re

SH_PREFIXES = ("600", "601", "603", "605", "688")
SZ_PREFIXES = ("000", "001", "002", "003", "300", "301")


def normalize_symbol(raw: str) -> str:
    """将各类输入规范为 600519.SH 格式."""
    s = raw.strip().upper().replace(" ", "")
    if "." in s:
        code, ex = s.split(".", 1)
        ex = ex.upper()
        if ex in ("SH", "SS", "XSHG"):
            return f"{code.zfill(6)}.SH"
        if ex in ("SZ", "XSHE"):
            return f"{code.zfill(6)}.SZ"
    s = re.sub(r"[^0-9A-Z]", "", s)
    if s.startswith(("SH", "SZ")) and len(s) >= 8:
        ex = s[:2]
        code = s[2:8]
        return f"{code}.{ex}"
    code = s[-6:].zfill(6) if s.isdigit() or len(s) >= 6 else s.zfill(6)
    if code.startswith(SH_PREFIXES):
        return f"{code}.SH"
    if code.startswith(SZ_PREFIXES):
        return f"{code}.SZ"
    raise ValueError(f"无法识别股票代码: {raw}")


def split_symbol(symbol: str) -> tuple[str, str]:
    code, ex = symbol.split(".")
    return code, ex
