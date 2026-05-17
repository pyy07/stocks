## ADDED Requirements

### Requirement: 股票池同步

系统 SHALL 维护沪深 A 股股票列表，包含代码、名称、交易所、上市状态及 ST 标记。

#### Scenario: 全量同步股票列表

- **WHEN** 用户执行 `stocks sync --universe`
- **THEN** 更新本地 `securities` 表
- **AND** 每条记录包含规范化代码 `symbol`、原始代码、`name`、`exchange`、`is_st`、`list_status`

#### Scenario: 代码规范化

- **WHEN** 用户输入 `600519`、`sh600519` 或 `600519.SH`
- **THEN** 系统统一解析为 canonical 格式 `600519.SH`

### Requirement: 交易日历

系统 SHALL 提供 A 股交易日历，用于判断某日是否为交易日及获取相邻交易日。

#### Scenario: 判断是否交易日

- **WHEN** 用户查询 `2025-05-11`（假设为周日）
- **THEN** 返回 `is_trading_day: false`

#### Scenario: 获取上一交易日

- **WHEN** 用户请求「截至今日的上一个交易日」
- **THEN** 返回不超过今日的最近一个交易日日期

### Requirement: 行业分类（可选元数据）

系统 SHALL 在数据源可用时同步股票所属行业或概念板块标签，供筛选使用。

#### Scenario: 行业标签可用

- **WHEN** 股票池同步完成且数据源返回行业字段
- **THEN** `securities` 或关联表保存 `industry` 字段
- **AND** 筛选模块可按行业过滤
