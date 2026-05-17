## ADDED Requirements

### Requirement: 技术指标计算

系统 SHALL 基于 OHLCV 序列计算常用技术指标，至少包含：MA、EMA、MACD、RSI、KDJ、BOLL。

#### Scenario: 计算 MA 与 MACD

- **WHEN** 用户提供不少于 60 个交易日的收盘价序列
- **AND** 请求 `MA(5)`, `MA(20)`, `MACD(12,26,9)`
- **THEN** 返回与输入等长的序列（前期不足窗口的值为 null）
- **AND** MACD 输出包含 `dif`, `dea`, `macd` 列

#### Scenario: 数据不足

- **WHEN** 交易日数量少于指标所需最小窗口
- **THEN** 返回可读错误，说明最少需要的天数

### Requirement: 指标 CLI 输出

系统 SHALL 通过 CLI 展示指定股票最近 N 个交易日的指标值。

#### Scenario: 查看指标表

- **WHEN** 用户执行 `stocks indicators 600519.SH --days 30`
- **THEN** 输出最近 30 行包含日期、收盘价及所请求指标列的表格

### Requirement: 信号标注（基础）

系统 SHALL 支持基于指标阈值的简单信号标注，供筛选模块复用。

#### Scenario: MACD 金叉标注

- **WHEN** 某日 `dif` 上穿 `dea` 且前一日未上穿
- **THEN** 该日标记 `signal: macd_golden_cross`

#### Scenario: RSI 超买超卖

- **WHEN** RSI(14) > 70
- **THEN** 标记 `signal: rsi_overbought`
- **WHEN** RSI(14) < 30
- **THEN** 标记 `signal: rsi_oversold`
