# Project Context

## Purpose

个人 A 股投研与决策平台：**实时跟踪**行情、基本面与消息，通过**事件驱动**生成投资建议；支持**策略开发与回测**；提供 **Web 可视化**界面。交易下单首期 Mock，预留券商扩展。

## Tech Stack

- Python 3.11+（核心逻辑、回测、监控服务）
- **mootdx**（主数据源：实时/历史行情）
- **AkShare**（辅：基本面、新闻公告、行情兜底）
- **DuckDB**（行情、事件、建议、回测结果）
- **FastAPI** + WebSocket（API 与实时推送）
- **Vue 3 + Vite + TypeScript + ECharts**（Web 前端，图表可用 vue-echarts）
- Typer CLI（同步、回测、运维）

## Project Conventions

### Code Style

- 注释与 UI 文案使用简体中文
- Python: snake_case；TypeScript: camelCase
- 股票代码：`600519.SH`、`000001.SZ`

### Architecture Patterns

- `DataProvider` + `ProviderChain`（mootdx → AkShare）
- `EventBus` 进程内发布/订阅；`MonitorService` 产出领域事件
- `AdviceEngine` 响应事件与手动请求
- `Strategy` + `BacktestEngine`（A 股 T+1、涨跌停）
- `BrokerAdapter` + `MockBroker`（预留实盘）
- 业务在 `stocks/`，Web 在 `web/`，API 在 `stocks/api/`

### Testing Strategy

- 指标、回测撮合、事件防抖：单元测试
- DataProvider / EventBus：mock 集成测试
- Web：关键 API 契约测试

### Git Workflow

- 按 OpenSpec change 分支开发，提案获批后实现

## Domain Context

- **市场**: 沪深 A 股
- **规则**: T+1、涨跌停、ST、停牌
- **分析**: 技术信号 + 基本面 + 新闻事件 → 投资建议

## Important Constraints

- 第三方数据源稳定性有限；输出须含风险提示
- 首期无真实下单；回测结果不代表未来收益
- 实时性取决于 mootdx 轮询间隔，非交易所直连

## External Dependencies

- mootdx, AkShare, DuckDB
- FastAPI, uvicorn
- Vue 3, Vite, vue-echarts, ECharts
