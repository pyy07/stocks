## ADDED Requirements

### Requirement: 策略定义

系统 SHALL 支持以 Python 策略类或声明式 YAML 定义交易策略，策略可访问 bar 数据、指标与信号 API。

#### Scenario: Python 策略类

- **WHEN** 用户实现继承 `Strategy` 的类并重写 `on_bar(ctx, bar)`
- **THEN** 框架在回测/模拟时按 bar 顺序调用，并提供 `ctx.buy`、`ctx.sell`、`ctx.position`

#### Scenario: YAML 规则策略

- **WHEN** 用户提供 `strategy.yaml` 定义入场/出场条件（复用 screening 表达式语法）
- **THEN** 无需编写 Python 即可加载并回测

### Requirement: 历史回测引擎

系统 SHALL 对指定标的与日期范围执行回测，并遵守 A 股 T+1、涨跌停不可成交、手续费与滑点模型。

#### Scenario: 执行回测

- **WHEN** 用户执行 `stocks backtest run --strategy my_strategy --symbols 600519.SH --start 2020-01-01 --end 2024-12-31`
- **THEN** 输出收益曲线数据、总收益率、年化收益、最大回撤、夏普比率、胜率、交易次数

#### Scenario: T+1 约束

- **WHEN** 策略在 T 日发出买入信号
- **THEN** 最早 T+1 日开盘成交；当日买入不可当日卖出

#### Scenario: 涨跌停不可成交

- **WHEN** 回测日涨停且策略买入
- **THEN** 该笔买单视为未成交或部分成交（按配置 `limit_policy`）

### Requirement: 回测结果存储

系统 SHALL 将回测 run 元数据与权益曲线存入 DuckDB，供 Web 可视化复用。

#### Scenario: 保存回测 run

- **WHEN** 回测完成
- **THEN** 生成 `backtest_run_id` 并持久化参数、指标摘要与每日净值序列

### Requirement: 策略开发与验证工作流

系统 SHALL 支持策略目录约定与示例策略，便于本地迭代。

#### Scenario: 列出策略

- **WHEN** 用户执行 `stocks strategy list`
- **THEN** 输出 `strategies/` 目录下可用策略名称

#### Scenario: 快速冒烟回测

- **WHEN** 用户执行 `stocks backtest run --strategy demo --quick`（最近 1 年、单股）
- **THEN** 在 30 秒内完成并输出摘要（开发调试用）
