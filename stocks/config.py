from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, Field


class BacktestConfig(BaseModel):
    commission: float = 0.00025
    stamp_tax: float = 0.001
    slippage: float = 0.001


class AppConfig(BaseModel):
    data_dir: Path = Path.home() / ".stocks"
    duckdb_path: str = "stocks.duckdb"
    providers: list[str] = Field(default_factory=lambda: ["mootdx", "akshare"])
    tdx_dir: str = ""
    monitor_interval: int = 3
    fundamental_interval: int = 3600
    news_keywords: list[str] = Field(default_factory=list)
    backtest: BacktestConfig = Field(default_factory=BacktestConfig)
    api_host: str = "127.0.0.1"
    api_port: int = 8000

    @property
    def db_path(self) -> Path:
        p = Path(self.duckdb_path)
        if p.is_absolute():
            return p
        return self.data_dir / p

    @property
    def watchlist_path(self) -> Path:
        return self.data_dir / "watchlist.yaml"

    @property
    def advice_policy_path(self) -> Path:
        return self.data_dir / "advice_policy.yaml"


_config: AppConfig | None = None


def load_config(path: str | Path | None = None) -> AppConfig:
    global _config
    if _config is not None and path is None:
        return _config

    candidates = []
    if path:
        candidates.append(Path(path))
    env_path = os.environ.get("STOCKS_CONFIG")
    if env_path:
        candidates.append(Path(env_path))
    candidates.append(Path.cwd() / "config.yaml")
    candidates.append(Path(__file__).resolve().parent.parent / "config.yaml")

    data: dict[str, Any] = {}
    for c in candidates:
        if c.exists():
            with open(c, encoding="utf-8") as f:
                raw = yaml.safe_load(f) or {}
            if "data_dir" in raw and isinstance(raw["data_dir"], str):
                raw["data_dir"] = Path(os.path.expanduser(raw["data_dir"]))
            data = raw
            break

    _config = AppConfig(**data)
    _config.data_dir.mkdir(parents=True, exist_ok=True)
    return _config


def reset_config() -> None:
    global _config
    _config = None
