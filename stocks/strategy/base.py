from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field


@dataclass
class StrategyContext:
    cash: float = 1_000_000.0
    position: int = 0
    available_to_sell: int = 0
    pending_buys: list = field(default_factory=list)

    def buy(self, qty: int) -> None:
        self.pending_buys.append(qty)

    def sell(self, qty: int) -> None:
        self.position = max(0, self.position - qty)
        self.available_to_sell = max(0, self.available_to_sell - qty)


class Strategy(ABC):
    name: str = "base"

    @abstractmethod
    def on_bar(self, ctx: StrategyContext, bar: dict) -> None:
        pass
