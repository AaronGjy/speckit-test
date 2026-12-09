# Implementation Plan: LLM Chat Streaming

**Branch**: `001-llm-chat-streaming` | **Date**: 2026-12-09 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-llm-chat-streaming/spec.md`

## Summary

构建单用户、无需登录的本地 Web 对话应用：用户在浏览器中发送消息，服务端通过统一
provider 接口调用支持流式输出的大模型，以 SSE 增量推送回复；会话与消息持久化到本地，
上下文按确定规则裁剪，凭证仅从 env 文件读取。方案基于 Python、FastAPI、SQLite 与零构建
前端，遵循宪法中的可替换、可审计、测试先行与流式可靠性要求。

## Technical Context

**Language/Version**: Python 3.13（本机可用版本；现有 pyproject.toml 声明 >=3.15 无法本地运行，见 research.md 决策）

**Primary Dependencies**: FastAPI + uvicorn（HTTP/SSE）、httpx（模型流式请求）、python-dotenv（env 配置）、sqlite3 标准库（持久化）、pytest + pytest-asyncio（测试）

**Storage**: SQLite 单文件数据库，保存会话、消息与生成状态；凭证不入库

**Testing**: pytest + pytest-asyncio；mock provider 隔离真实模型；上下文组装快照测试

**Target Platform**: 本地运行、浏览器访问（Windows 优先，代码跨平台兼容）

**Project Type**: web-service（本地单用户 Web 应用）

**Performance Goals**: 首字节 <= 2 秒；异常提示 <= 5 秒；流式增量持续可见

**Constraints**: 凭证仅来自 env；日志禁止含消息正文；上下文裁剪确定且告知用户；单用户无登录

**Scale/Scope**: 单用户；数十个会话、每会话数百条消息；默认保留 30 天

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle | Gate | Status | Evidence |
|-----------|------|--------|----------|
| I. 对话优先架构 | 能力围绕会话与消息 | PASS | 数据模型以 Conversation/Message 为中心，接口按会话组织 |
| II. 模型供应商可替换 | 不绑定厂商 SDK | PASS | 统一 Provider 接口 + httpx 通用流式 HTTP，能力矩阵声明 |
| III. 上下文与状态治理 | 组装可审计、状态可持久化 | PASS | 组装器记录 token 预算与裁剪策略；SQLite 持久化完整历史 |
| IV. 测试先行 | 先测试、mock 模型 | PASS | pytest + mock provider + 快照测试纳入任务 |
| V. 可观测性与流式可靠性 | 结构化日志、中断恢复 | PASS | 结构化日志字段与 SSE 中断/超时/重试契约 |
| 数据与模型安全 | 凭证 env 化、脱敏、输出过滤 | PASS | .env 加载、持久化脱敏、输出过滤步骤 |
| 开发工作流与质量门禁 | spec → plan → tasks | PASS | 已按顺序产出 spec 与 plan，tasks 留待下一步 |

**Post-design re-check**: Phase 0/1 设计完成后所有门禁仍为 PASS，无新增违规。

所有门禁通过，无需填写 Complexity Tracking。

## Project Structure

### Documentation (this feature)

```text
specs/001-llm-chat-streaming/
├── plan.md              # 本文件
├── research.md          # Phase 0 技术决策
├── data-model.md        # Phase 1 数据模型
├── quickstart.md        # Phase 1 验证指南
├── contracts/
│   └── api.md           # Phase 1 HTTP/SSE 接口契约
└── tasks.md             # Phase 2 输出（本命令不创建）
```

### Source Code (repository root)

```text
src/
├── config.py            # .env 配置加载与校验
├── models.py            # Conversation / Message 数据定义
├── storage.py           # SQLite 持久化与 30 天清理
├── context.py           # 上下文组装、token 预算与裁剪
├── provider/
│   ├── base.py          # 统一 Provider 接口与能力矩阵
│   └── http_provider.py # OpenAI 兼容流式 HTTP 实现
├── service.py           # 会话与消息业务编排
├── api.py               # FastAPI 路由与 SSE 流式响应
└── logging.py           # 结构化日志与脱敏

web/
├── index.html           # 对话界面
└── app.js               # 发送消息、SSE 消费、停止生成

tests/
├── unit/                # 上下文组装、存储、配置、脱敏
├── contract/            # API 契约与 SSE 事件格式
└── integration/         # 端到端流式对话（mock provider）

.env.example             # 凭证与端点配置样例（不含真实值）
```

**Structure Decision**: 采用单项目 Python Web 应用结构：后端 `src/`、零构建前端 `web/`、
测试 `tests/`。单用户场景不需要账号体系与多租户隔离，避免拆分多个服务带来的复杂度。

## Complexity Tracking

无宪法违规，本节不适用。
