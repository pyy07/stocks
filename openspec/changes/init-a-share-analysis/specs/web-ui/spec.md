## ADDED Requirements

### Requirement: Web 应用骨架

系统 SHALL 提供基于浏览器的可视化界面，包含行情看板、自选股、投资建议、事件时间轴、策略回测结果展示。

#### Scenario: 访问首页

- **WHEN** 用户打开 `http://localhost:8000`
- **THEN** 展示自选股行情卡片、最新投资建议列表与系统运行状态

### Requirement: API 与实时推送

系统 SHALL 通过 FastAPI 暴露 REST API，并通过 WebSocket 推送 `QuoteUpdated`、`AdviceGenerated` 等事件。

#### Scenario: WebSocket 订阅

- **WHEN** 前端连接 `ws://localhost:8000/ws/events`
- **THEN** 服务端推送自选股相关的实时行情与新生成的投资建议 JSON

#### Scenario: K 线图表 API

- **WHEN** 前端请求 `GET /api/bars?symbol=600519.SH&freq=1d&limit=120`
- **THEN** 返回 OHLCV 序列供 K 线图组件渲染

### Requirement: 核心页面

系统 SHALL 至少包含以下页面或等价路由视图：

| 路由 | 功能 |
|------|------|
| `/` | 仪表盘：自选股快照、最新建议 |
| `/stock/:symbol` | 个股详情：K 线、指标、基本面、建议历史 |
| `/events` | 事件时间轴：行情/新闻/建议 |
| `/strategies` | 策略列表与回测提交 |
| `/backtest/:id` | 回测报告：权益曲线、指标、成交明细 |

#### Scenario: 个股 K 线页

- **WHEN** 用户进入 `/stock/600519.SH`
- **THEN** 展示交互式 K 线图（含 MA/MACD 等叠加）及侧边栏最新建议与基本面摘要

#### Scenario: 回测报告页

- **WHEN** 用户打开 `/backtest/{run_id}`
- **THEN** 展示净值曲线、关键指标卡片与交易明细表

### Requirement: 前端技术栈

系统 SHALL 使用 Vue 3 + Vite + TypeScript 构建 SPA，路由使用 Vue Router，状态管理可使用 Pinia；图表使用 ECharts（推荐 vue-echarts）或 Lightweight Charts；后端 FastAPI 提供静态资源托管或开发时代理。

#### Scenario: 本地开发启动

- **WHEN** 用户执行 `stocks web dev`
- **THEN** 同时启动 API 服务与前端 dev server（或单命令热重载）

### Requirement: 监控控制

系统 SHALL 在 Web 界面提供跟踪服务启停与刷新间隔配置。

#### Scenario: Web 启停监控

- **WHEN** 用户在仪表盘点击「开始监控」
- **THEN** 调用 `POST /api/monitor/start` 启动 `event-monitor` 服务
- **AND** UI 显示运行中与最近事件时间
