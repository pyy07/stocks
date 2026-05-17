# Tasks: init-a-share-analysis

> 按阶段勾选；实现前须提案获批。

## 0. 项目骨架

- [x] 0.1 初始化 monorepo：`stocks/` Python 包、`web/` Vue 3 应用、`pyproject.toml`
- [x] 0.2 DuckDB schema（bars, securities, events, advice_log, backtest_*）
- [x] 0.3 `config.yaml`、ProviderChain（mootdx → AkShare）
- [x] 0.4 `stocks init-db`

## 1. MVP — 数据 + 只读 Web

- [x] 1.1 DataProvider / MootdxProvider / AkShareProvider
- [x] 1.2 股票池、交易日历、日线 sync + DuckDB upsert
- [x] 1.3 watchlist CRUD
- [x] 1.4 FastAPI 骨架：`/api/watchlist`, `/api/bars`, `/api/quote`
- [x] 1.5 Vue 仪表盘：自选股卡片、基础 K 线（vue-echarts）
- [x] 1.6 `stocks web dev` 一键启动

## 2. v1 — 筛选、指标、建议（手动）

- [x] 2.1 技术指标库 + `/api/indicators`
- [x] 2.2 stock-screening + `stocks screen`
- [x] 2.3 AdviceEngine + advice_policy.yaml + `/api/advice`
- [x] 2.4 Web 个股页：K 线叠加指标、建议侧栏

## 3. v2 — 事件驱动监控

- [x] 3.1 EventBus + 事件模型 + DuckDB `events` 写入
- [x] 3.2 MonitorService（行情轮询、交易时段判断）
- [x] 3.3 fundamental 定时刷新 + NewsAdapter（AkShare）
- [x] 3.4 AdviceEngine 订阅事件 + 防抖 + advice_log
- [x] 3.5 WebSocket `/ws/events` + Web 事件时间轴页
- [x] 3.6 `stocks monitor start|stop` + Web 监控启停

## 4. v3 — 策略回测

- [x] 4.1 Strategy 基类 + YAML 策略加载
- [x] 4.2 BacktestEngine（T+1、涨跌停、费用、滑点）
- [x] 4.3 `stocks backtest run` + 结果持久化
- [x] 4.4 Web `/strategies`、`/backtest/:id` 报告页
- [x] 4.5 MockBroker + `stocks order --dry-run`

## 5. 质量与示例

- [x] 5.1 单元测试：指标、回测撮合、事件防抖
- [x] 5.2 示例：`examples/advice_policy.yaml`, `strategies/demo.py`
- [x] 5.3 `openspec validate init-a-share-analysis --strict`
