# Research: LLM Chat Streaming

## Python 版本基线

- Decision: 采用 Python 3.13 作为开发运行基线；后续任务中把 `pyproject.toml` 的 `requires-python`
  调整为 `>=3.11`
- Rationale: 本机可用解释器为 3.13.9，现有声明 `>=3.15` 无法在当前环境运行；3.11 是核心依赖
  的最低兼容版本
- Alternatives considered: 升级到 Python 3.15（当前环境不可用，阻塞开发）；保留 `>=3.15`
  （无法本地验证）

## 流式传输协议

- Decision: 使用 Server-Sent Events (SSE) 向浏览器推送增量内容
- Rationale: 服务端单向增量推送与模型流式输出天然匹配；浏览器原生支持，事件标识与断线处理简单
- Alternatives considered: WebSocket（双向能力用不上，增加连接管理复杂度）；长轮询（延迟高、体验差）

## 前端交付方式

- Decision: 原生 HTML + JavaScript，不引入前端构建链
- Rationale: 单用户本地工具界面规模小，原生实现足以覆盖发送、流式渲染、停止与会话列表
- Alternatives considered: React/Vue（增加依赖与构建步骤，收益有限）；Streamlit/Gradio
  （流式细节可控性较差）

## 模型调用与供应商隔离

- Decision: 通过统一 Provider 接口 + httpx 调用 OpenAI 兼容流式 HTTP 接口；凭证与地址来自 `.env`
- Rationale: 不绑定厂商 SDK，满足宪法原则 II；兼容格式覆盖主流服务，切换端点无需改业务逻辑
- Alternatives considered: 直接集成厂商 SDK（违反可替换原则）；自研协议（无必要）

## 本地持久化

- Decision: SQLite 单文件数据库，保存会话、消息与生成状态；到期清理在应用启动时执行
- Rationale: 单用户本地场景无需独立数据库服务；标准库 sqlite3 零额外依赖，事务与查询能力足够
- Alternatives considered: JSON 文件（并发与查询能力弱）；PostgreSQL（需要额外服务，超出单用户需要）

## 上下文裁剪策略

- Decision: 按消息顺序从旧到新裁剪，保留系统提示与最近 N 条消息；裁剪事件记入日志并在界面告知用户，
  完整历史不删除
- Rationale: 规则确定可审计，满足宪法原则 III 与已确认澄清；用户仍可查看完整历史
- Alternatives considered: 自动摘要旧消息（丢失原文且需额外模型调用）；静默截断（违反宪法与规格）

## 测试策略

- Decision: pytest + pytest-asyncio；Provider 以 mock 实现注入；上下文组装使用快照测试；
  日志脱敏做专项断言
- Rationale: 满足宪法原则 IV；隔离真实模型服务使测试可重复、无成本
- Alternatives considered: 依赖真实模型服务测试（不可重复、有成本、网络波动导致假失败）
