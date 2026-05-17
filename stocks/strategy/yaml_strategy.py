from __future__ import annotations

from pathlib import Path

import yaml

from stocks.strategy.base import Strategy, StrategyContext


class YamlStrategy(Strategy):
    def __init__(self, config: dict) -> None:
        self.config = config
        self.name = config.get("name", "yaml_strategy")
        self.entry = config.get("entry", [])
        self.exit = config.get("exit", [])

    def on_bar(self, ctx: StrategyContext, bar: dict) -> None:
        if _match(bar, self.entry) and ctx.position == 0:
            ctx.buy(100)
        if _match(bar, self.exit) and ctx.available_to_sell > 0:
            ctx.sell(ctx.available_to_sell)


def _match(bar: dict, rules: list[dict]) -> bool:
    for r in rules:
        field = r["field"]
        op = r.get("op", ">")
        val = r["value"]
        x = bar.get(field)
        if x is None:
            return False
        if op == ">" and not (x > val):
            return False
        if op == "<" and not (x < val):
            return False
    return True


def load_yaml_strategy(path: Path) -> YamlStrategy:
    with open(path, encoding="utf-8") as f:
        return YamlStrategy(yaml.safe_load(f))
