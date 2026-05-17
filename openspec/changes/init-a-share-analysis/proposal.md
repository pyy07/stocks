# Change: 初始化 A 股股票分析平台

## Why

项目从零开始，需要一套可落地的 A 股分析能力规划：覆盖行情数据、实时/基本面/消息跟踪、事件驱动投资建议、策略回测、Web 可视化，并符合 A 股市场规则。本提案定义分阶段交付范围，便于后续按 OpenSpec 逐项实现与验收。

## What Changes

- 新增 **11** 个能力域规格（capability specs）：
  - `market-data`：行情与历史数据接入、DuckDB 缓存
  - `stock-universe`：股票池、行业分类、交易日历
  - `technical-analysis`：技术指标与信号
  - `stock-screening`：条件选股
  - `fundamental-analysis`：财务与估值指标
  - `watchlist`：自选股与快照对比
  - `investment-advice`：投资建议（含事件驱动触发）
  - `order-execution`：交易下单扩展点（首期 Mock）
  - **`event-monitor`**：实时行情/基本面/消息跟踪与事件总线
  - **`strategy-backtest`**：策略定义与历史回测（T+1、涨跌停）
  - **`web-ui`**：Web 可视化（FastAPI + Vue 3）
- 新增 `design.md`：事件架构、回测模型、Web 分层、分阶段路线图
- 更新 `openspec/project.md`

## Impact

- Affected specs: 全部为新增
- Affected code: Python 核心包、`web/` 前端、`api/` FastAPI 服务、后台 `monitor` 进程
- 非目标（本 change 末期或另提案）：真实券商实盘、付费 Level-2、LLM 自动读新闻、高频毫秒级交易

## 分阶段交付建议

| 阶段 | 目标 | 主要能力 |
|------|------|----------|
| **MVP** | 能查、能存、能盯 | market-data, stock-universe, watchlist, web-ui（只读看板） |
| **v1** | 能筛、能建议、能看 | technical-analysis, stock-screening, investment-advice, web-ui（个股/K线） |
| **v2** | 能跟、能推 | event-monitor, fundamental-analysis, investment-advice（事件驱动）, web-ui（WebSocket） |
| **v3** | 能测、能验 | strategy-backtest, web-ui（回测报告）, order-execution（Mock） |
| **v4** | 进阶（另提案） | 真实券商下单、推送通知（钉钉/微信）、北交所 |

## 已确认决策

1. **数据源**：mootdx 为主，AkShare 为辅；新闻/公告初期走 AkShare 或 RSS 适配器
2. **存储**：DuckDB（行情、事件、建议日志、回测结果）
3. **交付形态**：**CLI + Web**（FastAPI 后端 + Vue 3 前端）
4. **建议触发**：**事件驱动**（行情/基本面/消息 → 规则 → AdviceEngine）
5. **策略**：支持 Python 策略类 + YAML 声明式；回测含 A 股 T+1 与涨跌停约束

## 开放问题（实现前需确认）

1. mootdx 通达信路径：自动探测 vs `config.yaml` 显式配置？
2. 新闻源首期范围：仅 AkShare 公告/新闻接口，还是接入指定 RSS？
3. 回测默认手续费与滑点参数（如万 2.5、0.1% 滑点）是否采用行业默认值？
