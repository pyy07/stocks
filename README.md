# Stocks - A股投研分析平台

实时跟踪行情/基本面/消息，事件驱动投资建议，策略回测，Vue 3 Web 可视化。

## 快速开始

```bash
# 安装 Python 依赖
pip install -e ".[dev]"

# 初始化数据库与默认自选股
stocks init-db
cp examples/watchlist.yaml ~/.stocks/watchlist.yaml
cp examples/advice_policy.yaml ~/.stocks/advice_policy.yaml

# 同步数据（需网络，mootdx 不可用时自动降级 AkShare）
stocks sync --universe
stocks sync -s 600519.SH -s 000001.SZ

# 安装前端
cd web && npm install && cd ..

# 启动 Web（API + 前端同一地址）
stocks web --dev
```

- 访问: http://127.0.0.1:8000
- `--dev`：后端热重载 + 前端 `vite build --watch`（改 Vue 后刷新浏览器即可）

## 常用命令

```bash
stocks quote 600519.SH
stocks advise -w
stocks screen -c examples/screen_rules.yaml
stocks backtest run -s strategies/demo.yaml --symbols 600519.SH
stocks order --dry-run buy 600519.SH --qty 100
```

## 配置

编辑项目根目录 `config.yaml` 或 `~/.stocks/` 下配置文件。
