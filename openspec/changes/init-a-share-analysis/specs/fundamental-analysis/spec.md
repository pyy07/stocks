## ADDED Requirements

### Requirement: 基本面指标获取

系统 SHALL 拉取并缓存个股核心基本面指标，至少包含：PE（TTM）、PB、ROE、营业收入同比增速、净利润同比增速。

#### Scenario: 查询单股基本面

- **WHEN** 用户执行 `stocks fundamental 600519.SH`
- **THEN** 输出上述指标及数据截止日期 `as_of_date`

#### Scenario: 数据缺失

- **WHEN** 数据源暂不提供某指标
- **THEN** 该字段显示为 `N/A`，不导致命令崩溃

### Requirement: 基本面本地缓存

系统 SHALL 缓存基本面数据并按股票代码更新，避免重复全量拉取。

#### Scenario: 缓存更新

- **WHEN** 用户再次查询且缓存未过期（默认 1 个交易日）
- **THEN** 直接返回缓存值

- **WHEN** 缓存过期或用户指定 `--refresh`
- **THEN** 重新拉取并覆盖缓存

### Requirement: 财报披露标注

系统 SHALL 在输出中标注指标来源报告期（如 `2024Q3`），避免用户误将滞后数据当作实时。

#### Scenario: 显示报告期

- **WHEN** 基本面数据来自 2024 年三季报
- **THEN** 输出包含 `report_period: 2024Q3`
