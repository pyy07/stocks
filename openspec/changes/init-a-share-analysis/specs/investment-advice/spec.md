## ADDED Requirements

### Requirement: 投资建议生成

系统 SHALL 基于技术面信号（及 v2 基本面指标）为指定股票生成投资建议，包含评级、置信度、理由列表与风险提示。

#### Scenario: 单股建议输出

- **WHEN** 用户执行 `stocks advise 600519.SH`
- **THEN** 输出 `rating`（`buy` | `hold` | `sell`）、`confidence`（0.0–1.0）、`reasons`（至少一条可读中文理由）
- **AND** 输出固定风险提示（如「仅供参考，不构成承诺收益」）

#### Scenario: 自选股批量建议

- **WHEN** 用户执行 `stocks advise --watchlist`
- **THEN** 对自选股列表逐只生成建议并以表格汇总
- **AND** 可按 `rating` 或 `confidence` 排序

### Requirement: 建议策略可配置

系统 SHALL 支持通过 YAML 配置文件定义信号权重与评级阈值，便于调整建议逻辑而无需改代码。

#### Scenario: 加载策略配置

- **WHEN** 存在 `advice_policy.yaml` 且定义 `macd_golden_cross: +2`、`rsi_overbought: -1` 等权重
- **THEN** `AdviceEngine` 按加权得分映射到 buy/hold/sell 阈值

#### Scenario: 默认策略

- **WHEN** 用户未指定 `--policy`
- **THEN** 使用内置默认策略文件

### Requirement: 建议可追溯

系统 SHALL 在建议输出中列出触发该评级的关键信号，便于用户理解决策依据。

#### Scenario: 理由与信号对应

- **WHEN** 评级为 `buy` 且因 MACD 金叉与收盘价站上 MA20
- **THEN** `reasons` 包含对应描述，如「MACD 金叉」「收盘价站上 20 日均线」

### Requirement: 基本面因子接入（v2）

系统 SHALL 在基本面数据可用后将估值与质量指标纳入建议评分。

#### Scenario: 高估值降级

- **WHEN** `pe_ttm` 高于策略配置的 `pe_max` 阈值
- **THEN** 建议得分下调或评级不高于 `hold`
- **AND** `reasons` 包含「估值偏高（PE TTM=xx）」

### Requirement: 事件驱动触发

系统 SHALL 响应 `event-monitor` 发布的事件自动重算建议，而非仅支持 CLI 手动触发。

#### Scenario: 事件触发建议

- **WHEN** `event-monitor` 发布 `SignalTriggered` 或满足条件的 `QuoteUpdated`
- **THEN** `AdviceEngine` 生成建议并发布 `AdviceGenerated`
- **AND** Web 与 `advice_log` 同步更新
