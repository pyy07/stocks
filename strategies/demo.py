from stocks.strategy.base import Strategy, StrategyContext


class DemoStrategy(Strategy):
    name = "demo_py"

    def on_bar(self, ctx: StrategyContext, bar: dict) -> None:
        rsi = bar.get("rsi14")
        if rsi is None:
            return
        if ctx.position == 0 and rsi < 35:
            ctx.buy(100)
        elif ctx.available_to_sell > 0 and rsi > 70:
            ctx.sell(ctx.available_to_sell)
