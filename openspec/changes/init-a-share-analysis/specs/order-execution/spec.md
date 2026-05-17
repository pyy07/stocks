## ADDED Requirements

### Requirement: 券商适配器接口

系统 SHALL 定义 `BrokerAdapter` 协议，统一下单、撤单与持仓查询接口，供后续对接真实券商。

#### Scenario: 接口契约

- **WHEN** 实现新的券商适配器
- **THEN** 必须实现 `place_order`、`cancel_order`、`get_positions` 方法
- **AND** 使用统一的 `OrderRequest`（代码、方向、数量、价格类型）与 `OrderResult` 结构

### Requirement: Mock 券商实现（首期）

系统 SHALL 提供 `MockBroker` 作为默认实现，仅模拟订单流转，不向任何真实交易通道发送请求。

#### Scenario: 模拟下单

- **WHEN** 用户执行 `stocks order --dry-run buy 600519.SH --qty 100`
- **THEN** 返回模拟 `order_id`、状态 `filled` 或 `accepted`
- **AND** 日志明确标注「模拟成交，非实盘」

#### Scenario: 禁止静默实盘

- **WHEN** 配置中未启用真实券商且未传入 `--broker` 实盘参数
- **THEN** 系统不得调用任何真实下单 API

### Requirement: 订单与持仓模型

系统 SHALL 定义订单、成交与持仓的领域模型，供投资建议后续一键下单（v3）复用。

#### Scenario: 订单持久化（可选）

- **WHEN** Mock 下单成功
- **THEN** 可将订单记录写入本地 `orders` 表供查询
- **AND** `stocks orders list` 可查看历史模拟单

### Requirement: 真实券商接入预留（v3，本 change 仅规格）

系统 SHALL 在配置结构中预留 `broker` 段（`type`、`endpoint`、`account_id` 等），首期不实现具体券商驱动。

#### Scenario: 配置占位

- **WHEN** 用户查看 `config.yaml` 示例
- **THEN** 包含注释掉的 `broker` 配置块及支持的 `type` 枚举（如 `mock`、`qmt`，后续扩展）
