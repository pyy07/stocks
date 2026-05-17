## ADDED Requirements

### Requirement: 筛选规则配置

系统 SHALL 支持通过 YAML 配置文件定义选股条件，包含字段名、比较运算符与阈值。

#### Scenario: 技术面条件筛选

- **WHEN** 规则为 `close > ma20` 且 `macd.dif > macd.dea`
- **AND** 使用最近一个交易日的缓存数据
- **THEN** 返回满足条件的股票代码列表

#### Scenario: 排除 ST

- **WHEN** 规则包含 `exclude_st: true`（默认）
- **THEN** 结果不包含 `is_st=true` 的股票

### Requirement: 全市场扫描

系统 SHALL 对本地已缓存行情的股票池执行批量筛选，并输出可排序的结果表。

#### Scenario: 执行扫描

- **WHEN** 用户执行 `stocks screen --config rules.yaml`
- **THEN** 输出匹配股票代码、名称、关键触发字段值
- **AND** 显示扫描基于的交易日期

#### Scenario: 无匹配结果

- **WHEN** 没有任何股票满足条件
- **THEN** 输出「无匹配」提示，退出码为 0

### Requirement: 与基本面筛选组合（v2）

系统 SHALL 在 `fundamental-analysis` 可用后，支持在同一规则文件中混合基本面字段（如 `pe_ttm < 30`）。

#### Scenario: 混合筛选

- **WHEN** 规则同时包含 `pe_ttm < 30` 与 `close > ma60`
- **THEN** 仅返回同时满足两类条件的股票
