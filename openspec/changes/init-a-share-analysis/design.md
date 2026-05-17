# Design: A 股股票分析平台

## Context

面向个人投研与决策的 A 股平台：实时跟踪行情、基本面与消息，通过**事件驱动**触发投资建议；支持**策略开发与回测**；提供 **Web 可视化** 看板与报告。交易下单首期 Mock，预留券商接口。

## Goals / Non-Goals

**Goals**

- mootdx 主 + AkShare 辅的数据接入与 DuckDB 存储
- 自选股实时跟踪、新闻/公告监控、事件总线
- 事件 → 规则 → `AdviceEngine` → Web/日志推送
- 策略定义（Python/YAML）与 A 股约束回测
- Web：仪表盘、K 线、事件轴、回测报告、WebSocket 实时更新

**Non-Goals**

- 首期真实券商下单、高频 HFT
- LLM 自动解读新闻全文（首期用关键词规则）
- 集群化部署与多用户权限（单机个人使用）

## Decisions

### 技术栈

| 层级 | 选型 |
|------|------|
| 语言 | Python 3.11+（核心）、TypeScript（Web） |
| 行情/数据 | mootdx（主）、AkShare（辅、基本面、新闻） |
| 存储 | DuckDB `~/.stocks/stocks.duckdb` |
| 事件 | 进程内 `asyncio` EventBus（首期）；接口预留 Redis 适配 |
| API | FastAPI + WebSocket |
| 前端 | Vue 3 + Vite + TypeScript + ECharts（vue-echarts 封装 K 线/曲线） |
| CLI | Typer（运维、回测、一次性任务） |
| 后台监控 | `stocks monitor` 独立进程或与 API 同进程可配置 |

### 系统架构

```
┌─────────────┐     WebSocket/REST      ┌──────────────┐
│  Vue Web    │ ◄──────────────────────►│   FastAPI    │
└─────────────┘                         └──────┬───────┘
                                               │
                    ┌──────────────────────────┼──────────────────────────┐
                    ▼                          ▼                          ▼
             ┌────────────┐            ┌─────────────┐           ┌──────────────┐
             │ EventBus   │◄───────────│MonitorSvc   │           │BacktestEngine│
             └─────┬──────┘            │(mootdx poll)│           └──────────────┘
                   │                   └──────┬──────┘
                   ▼                          │
            ┌─────────────┐                   ▼
            │AdviceEngine │            ┌─────────────┐
            └─────────────┘            │ DataProvider│
                   │                   │   Chain     │
                   ▼                   └─────────────┘
            ┌─────────────┐
            │   DuckDB    │
            └─────────────┘
```

### 事件驱动流

1. `MonitorService` 轮询 mootdx 自选股快照 → `QuoteUpdated`
2. 定时/触发拉取基本面 → `FundamentalUpdated`
3. `NewsAdapter` 拉取公告/新闻 → `NewsReceived`
4. `SignalEvaluator` 根据最新 bar/指标 → `SignalTriggered`
5. `AdviceEngine` 订阅上述事件 → 防抖 → `AdviceGenerated`
6. `WebSocketHub` 推送到前端；`advice_log` / `events` 表持久化

### 数据源分工

| 数据类型 | 主 | 辅 |
|----------|-----|-----|
| 实时/历史 OHLCV | mootdx | AkShare |
| 基本面 | AkShare | — |
| 新闻/公告 | AkShare（首期） | RSS 适配器（可扩展） |
| 股票列表 | AkShare | mootdx |

### DuckDB 表（扩展）

- `bars`, `securities` — 既有
- `events` — 统一事件流（type, symbol, payload JSON, ts）
- `advice_log` — 建议历史（rating, confidence, reasons, trigger_event_id）
- `news_items` — 新闻缓存
- `backtest_runs`, `backtest_equity`, `backtest_trades` — 回测

### 模块边界

```
stocks/
├── providers/       # Mootdx, AkShare, ProviderChain, NewsAdapter
├── storage/         # DuckDB
├── universe/
├── indicators/
├── screening/
├── fundamental/
├── watchlist/
├── events/          # EventBus, 事件模型, MonitorService
├── advice/          # AdviceEngine（订阅事件）
├── strategy/        # Strategy 基类, YAML 加载
├── backtest/        # BacktestEngine, A股成交模拟
├── broker/          # MockBroker
├── api/             # FastAPI routes, WebSocket
└── cli/

web/                 # Vue 3 SPA（Vite）
├── src/views/       # Dashboard, Stock, Events, Backtest
├── src/components/  # KLineChart, AdviceCard, ...
└── src/router/      # Vue Router
```

### 回测模型（A 股）

- **T+1**：买入当日不可卖；卖出使用 T+1 可用仓位
- **涨跌停**：涨停不可买入、跌停不可卖出（可配置）
- **费用**：佣金（默认万 2.5）、印花税（卖出千 1）、滑点（默认 0.1%）
- **撮合**：下一 bar 开盘价成交（或 configurable）

### Web 页面与 API 概要

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/watchlist` | 自选股 |
| GET | `/api/bars` | K 线 |
| GET | `/api/advice` | 建议列表 |
| GET | `/api/events` | 事件流 |
| POST | `/api/monitor/start\|stop` | 监控服务 |
| POST | `/api/backtest/run` | 提交回测 |
| GET | `/api/backtest/{id}` | 回测结果 |
| WS | `/ws/events` | 实时推送 |

### 投资建议引擎

- 手动：`stocks advise` / Web 按钮
- 自动：订阅 EventBus，策略见 `advice_policy.yaml`（含新闻关键词权重）

## Risks / Trade-offs

| 风险 | 缓解 |
|------|------|
| mootdx/通达信不可用 | ProviderChain 降级 AkShare；Web 显示数据源状态 |
| 轮询实时性不足 | 可配置间隔；后续 mootdx 订阅式接口 |
| 新闻延迟与噪音 | 关键词规则 + 防抖；新闻源可配置白名单 |
| DuckDB 并发写 | 监控与 API 单写队列或 WAL 模式；首期单进程 |
| 前后端分离复杂度 | `stocks web dev` 一键启动；生产 `stocks web` 托管静态构建产物 |

## Migration Plan

绿field，无迁移。`stocks init-db` 初始化全部表。

## Open Questions

- mootdx 通达信路径：自动探测 vs 配置？
- 新闻源首期清单？
- 回测默认费率确认？
