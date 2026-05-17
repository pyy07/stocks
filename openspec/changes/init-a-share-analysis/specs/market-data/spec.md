## ADDED Requirements

### Requirement: 行情数据拉取

系统 SHALL 通过可插拔的 `DataProvider` 从外部数据源拉取 A 股 OHLCV 日线数据，并支持按股票代码与日期范围请求。默认使用 `ProviderChain`：优先 **mootdx**，失败或缺数据时降级 **AkShare**。

#### Scenario: 拉取单股日线成功

- **WHEN** 用户提供有效代码（如 `600519.SH`）与起止日期
- **THEN** 返回按 `trade_date` 升序排列的 OHLCV 记录列表
- **AND** 每条记录包含 `open`, `high`, `low`, `close`, `volume`, `amount`（若数据源提供）
- **AND** 每条记录标注实际数据源 `source`（`mootdx` 或 `akshare`）

#### Scenario: mootdx 降级 AkShare

- **WHEN** mootdx 请求超时或返回空数据
- **THEN** 自动尝试 AkShare 拉取同一请求
- **AND** 日志记录降级原因

#### Scenario: 无效代码

- **WHEN** 用户提供无法识别的代码
- **THEN** 返回明确错误信息，不写入数据库

### Requirement: 行情本地缓存（DuckDB）

系统 SHALL 将已拉取的日线数据持久化到 DuckDB，并支持增量 upsert 以避免重复请求。

#### Scenario: 增量同步

- **WHEN** 本地已有某股票截至 `2025-05-10` 的数据
- **AND** 用户请求同步至最新交易日
- **THEN** 仅拉取 `2025-05-11` 及之后的记录
- **AND** 合并后 `(symbol, freq, trade_date)` 保持唯一

#### Scenario: 缓存命中

- **WHEN** 请求的日期范围完全落在本地 DuckDB 缓存内
- **AND** 用户未指定 `--force-refresh`
- **THEN** 直接从 DuckDB 读取，不调用外部 API

### Requirement: 实时快照查询

系统 SHALL 通过 mootdx 优先获取指定股票的最新价、涨跌幅、成交量等快照；mootdx 不可用时降级 AkShare。

#### Scenario: 查询最新快照

- **WHEN** 用户执行 `stocks quote 600519.SH`
- **THEN** 输出股票名称、最新价、涨跌额、涨跌幅、今开高低、成交量
- **AND** 标注数据时间、行情日期及 `source`
