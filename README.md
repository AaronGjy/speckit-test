# 大模型流式对话项目-黑熊怪

基于 GitHub Spec Kit（规范驱动开发 / SDD）构建的大模型对话 Web 应用。

## 项目简介

一个单用户的大模型对话应用，支持：

- **流式输出**：通过 SSE（Server-Sent Events）实时增量显示模型回复
- **多轮上下文**：同一会话内可连续追问，会话之间上下文隔离
- **会话管理**：创建、切换会话，标题由首条消息自动生成且可修改
- **中断与恢复**：可随时停止生成，服务异常时给出提示并可重试
- **安全配置**：模型 API key 和地址通过 `.env` 文件配置，不入库、不进日志

## Spec Kit 实施流程

本项目完整使用了 Spec Kit 的规范驱动开发流程，依次执行了以下命令：

### 1. `/speckit.constitution` — 确立项目宪法

定义了 5 条核心原则（对话优先架构、模型供应商可替换、上下文与状态治理、测试先行、可观测性与流式可靠性）及数据安全约束和治理规则。

### 2. `/speckit.specify` — 创建功能规格

基于需求描述"大模型对话项目，key 和地址写在 env 文件里，需要流式输出"，生成 `specs/001-llm-chat-streaming/spec.md`，包含 4 个用户故事、15 条功能需求和 8 项成功标准。

### 3. `/speckit.clarify` — 澄清歧义

通过 5 个澄清问题，明确了：单用户模式、生成期间新消息中断当前生成、会话默认保留 30 天、上下文超限时裁剪旧内容但保留完整历史、标题由首条消息自动生成。

### 4. `/speckit.plan` — 制定技术方案

生成 `plan.md`、`research.md`、`data-model.md`、`contracts/api.md`、`quickstart.md`，确定 Python + FastAPI + SQLite + 原生前端的技术栈，并通过宪法门禁检查。

### 5. `/speckit.tasks` — 拆解任务

将实现拆分为 41 个任务，按 7 个阶段组织：Setup、Foundational、4 个用户故事、Polish，每个故事包含先行的测试任务。

### 6. `/speckit.implement` — 执行实现

按 TDD 流程（先写测试确认红阶段，再实现至全绿）完成全部 41 个任务，15 个测试全部通过。

## 项目结构

```
src/
├── config.py              # .env 配置加载与校验
├── logging.py             # 结构化日志与脱敏
├── models.py              # 会话、消息、上下文实体
├── storage.py             # SQLite 持久化与到期清理
├── context.py             # 上下文组装与确定性裁剪
├── service.py             # 业务编排与流式事件
├── provider/
│   ├── base.py            # 统一 Provider 接口
│   └── http_provider.py   # OpenAI 兼容流式 HTTP 实现
└── api.py                 # FastAPI 应用与全部路由
web/
├── index.html             # 对话界面
└── app.js                 # SSE 消费、增量渲染、停止与重试
tests/
├── unit/                  # 单元测试
├── contract/              # 契约测试
└── integration/           # 集成测试
specs/001-llm-chat-streaming/
├── spec.md                # 功能规格
├── plan.md                # 实现计划
├── research.md            # 技术决策
├── data-model.md          # 数据模型
├── quickstart.md          # 验证指南
├── contracts/api.md       # API 契约
└── tasks.md               # 任务清单（全部完成）
```

## 启动方式

1. 复制配置模板并填写你的模型信息：

```powershell
copy .env.example .env
```

编辑 `.env`：

```env
API_KEY=你的模型key
BASE_URL=https://你的模型地址/v1
MODEL=模型名称
```

2. 启动服务（依赖已通过 `uv sync` 安装）：

```powershell
uv run uvicorn src.api:app --reload --host 127.0.0.1 --port 8000
```

3. 浏览器打开 `http://127.0.0.1:8000` 即可对话。

## 运行测试

```powershell
uv run pytest -q
```

当前状态：15 passed。

## 技术栈

- Python 3.11+
- FastAPI + uvicorn
- httpx（流式 HTTP 调用）
- SQLite（标准库，零外部服务）
- 原生 HTML / JavaScript（无前端构建链）
- pytest + pytest-asyncio

## Spec Kit 相关

项目保留了完整的 Spec Kit 制品：`.specify/` 目录（命令、模板、脚本、宪法）、`.codebuddy/commands/`（9 个斜杠命令）以及克隆的上游仓库 `spec-kit/`（已加入 `.gitignore`，不上传）。这些文件记录了从需求到实现的完整过程，可作为规范驱动开发的参考。
