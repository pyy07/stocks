## ADDED Requirements

### Requirement: 自选股持久化

系统 SHALL 允许用户维护命名自选股列表，持久化到本地配置文件（默认 `~/.stocks/watchlist.yaml`）。

#### Scenario: 添加自选股

- **WHEN** 用户执行 `stocks watch add 600519.SH --list default`
- **THEN** 该代码加入 `default` 列表且不重复

#### Scenario: 移除自选股

- **WHEN** 用户执行 `stocks watch remove 600519.SH`
- **THEN** 从所有列表或指定列表中删除该代码

### Requirement: 自选股快照对比

系统 SHALL 对自选股列表批量输出最新行情快照，便于快速浏览。

#### Scenario: 快照列表

- **WHEN** 用户执行 `stocks watch snapshot`
- **THEN** 以表格形式输出列表内每只股票的名称、最新价、涨跌幅、成交量
- **AND** 按涨跌幅或用户指定字段排序（`--sort`）

#### Scenario: 空列表

- **WHEN** 自选股列表为空
- **THEN** 提示用户先添加股票，退出码为非零
