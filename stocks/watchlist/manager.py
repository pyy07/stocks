from __future__ import annotations

from pathlib import Path

import yaml

from stocks.config import load_config
from stocks.universe.symbols import normalize_symbol

DEFAULT_WATCHLIST = {
    "default": ["600519.SH", "000001.SZ", "300750.SZ"],
}


class WatchlistManager:
    def __init__(self, path: Path | None = None) -> None:
        cfg = load_config()
        self.path = path or cfg.watchlist_path
        if not self.path.exists():
            self._save(DEFAULT_WATCHLIST)

    def _load(self) -> dict[str, list[str]]:
        with open(self.path, encoding="utf-8") as f:
            return yaml.safe_load(f) or {}

    def _save(self, data: dict[str, list[str]]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.path, "w", encoding="utf-8") as f:
            yaml.dump(data, f, allow_unicode=True, default_flow_style=False)

    def list_names(self) -> list[str]:
        return list(self._load().keys())

    def get(self, name: str = "default") -> list[str]:
        return self._load().get(name, [])

    def add(self, symbol: str, name: str = "default") -> None:
        sym = normalize_symbol(symbol)
        data = self._load()
        lst = data.setdefault(name, [])
        if sym not in lst:
            lst.append(sym)
        self._save(data)

    def remove(self, symbol: str, name: str = "default") -> None:
        sym = normalize_symbol(symbol)
        data = self._load()
        lst = data.get(name, [])
        if sym in lst:
            lst.remove(sym)
        self._save(data)

    def all_symbols(self) -> list[str]:
        syms: set[str] = set()
        for lst in self._load().values():
            syms.update(lst)
        return sorted(syms)
