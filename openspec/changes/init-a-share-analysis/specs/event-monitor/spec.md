## ADDED Requirements

### Requirement: 统一事件模型

系统 SHALL 定义领域事件类型，至少包含：`QuoteUpdated`、`FundamentalUpdated`、`NewsReceived`、`SignalTriggered`、`AdviceGenerated`。

#### Scenario: 行情事件发布

- **WHEN** 自选股收到新的实时快照且价格/涨跌幅相对上次有变化
- **THEN** 向事件总线发布 `QuoteUpdated` 事件，包含 `symbol`、`price`、`change_pct`、`timestamp`

#### Scenario: 新闻事件发布

- **WHEN** 新闻源检测到与自选股相关的新条目
- **THEN** 发布 `NewsReceived` 事件，包含 `symbol`（可空）、`title`、`url`、`published_at`

### Requirement: 实时跟踪服务

系统 SHALL 提供可后台运行的跟踪服务，在交易时段内轮询或订阅 mootdx 实时行情，并按配置间隔刷新基本面摘要。

#### Scenario: 启动跟踪

- **WHEN** 用户执行 `stocks monitor start` 或 Web 端点击「开始监控」
- **THEN** 对自选股列表启动行情拉取循环（可配置间隔，默认 3 秒）
- **AND** 非交易时段自动降频或暂停行情轮询

#### Scenario: 基本面定期刷新

- **WHEN** 跟踪服务运行且到达基本面刷新周期（默认每交易日 1 次）
- **THEN** 拉取自选股核心基本面并发布 `FundamentalUpdated` 事件

### Requirement: 事件驱动投资建议

系统 SHALL 订阅 `QuoteUpdated`、`FundamentalUpdated`、`NewsReceived`、`SignalTriggered` 事件，经规则匹配后触发 `AdviceEngine` 并发布 `AdviceGenerated`。

#### Scenario: 技术信号触发建议

- **WHEN** 某股 `QuoteUpdated` 导致 MACD 金叉等预置条件成立
- **THEN** 自动生成投资建议并发布 `AdviceGenerated`
- **AND** 建议记录写入 DuckDB `advice_log` 表

#### Scenario: 新闻情感规则（可配置）

- **WHEN** `NewsReceived` 命中关键词规则（如「业绩预告」「减持」）
- **THEN** 触发建议重算或风险降级（如 `hold` → 附带风险 `reasons`）

#### Scenario: 防抖

- **WHEN** 同一 `symbol` 在 60 秒内多次触发相同信号
- **THEN** 仅输出一次 `AdviceGenerated`，避免建议刷屏

### Requirement: 事件持久化与查询

系统 SHALL 将关键事件与建议写入 DuckDB，供 Web 时间轴与 CLI 查询。

#### Scenario: 查询事件流

- **WHEN** 用户请求 `GET /api/events?symbol=600519.SH&limit=50`
- **THEN** 返回按时间倒序的事件列表（含建议）
