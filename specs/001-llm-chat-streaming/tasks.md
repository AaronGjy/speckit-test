---

description: "Task list template for feature implementation"
---

# Tasks: LLM Chat Streaming

**Input**: Design documents from `/specs/001-llm-chat-streaming/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/

**Tests**: 项目宪法原则 IV 要求测试先行，因此本清单包含每个用户故事的测试任务，且必须在实现前编写并先失败。

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

- **Single project**: `src/`, `web/`, `tests/` at repository root（按 plan.md 的 Web 应用结构）

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Project initialization and basic structure

- [x] T001 按 plan.md 创建 `src/`、`web/`、`tests/unit/`、`tests/contract/`、`tests/integration/` 目录结构
- [x] T002 [P] 更新 `pyproject.toml`：将 `requires-python` 调整为 `>=3.11`（research.md 决策），添加 fastapi、uvicorn、httpx、python-dotenv、pytest、pytest-asyncio 依赖
- [x] T003 [P] 创建 `.env.example`，列出 API_KEY、BASE_URL、MODEL 样例占位值，不含真实凭证
- [x] T004 [P] 在 `pyproject.toml` 配置 pytest 测试发现与 asyncio 模式

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core infrastructure that MUST be complete before ANY user story can be implemented

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [x] T005 实现 env 配置加载与校验 `src/config.py`，覆盖 `data-model.md` 的 `ModelConnection.api_key`（仅内存、禁止持久化）、`ModelConnection.base_url`、`ModelConnection.model`；缺失必填项时启动失败并给出配置指引
- [x] T006 [P] 实现结构化日志与脱敏工具 `src/logging.py`，记录模型标识、耗时、token 用量、错误类型，禁止写入 `Message.content` 与凭证（宪法原则 V 与安全约束）
- [x] T007 [P] 实现实体定义 `src/models.py`，覆盖 `data-model.md` 的 `Conversation.title`（1-200 字符）、`Conversation.created_at`、`Conversation.updated_at`、`Conversation.status`（active/archived）、`Conversation.retention_expires_at`（created_at + 30 天可配置）、`Message.id`、`Message.conversation_id`、`Message.role`（user/assistant）、`Message.content`（非空、用户消息 <=4000 字符）、`Message.created_at`、`Message.status`（streaming/complete/interrupted/failed）、`Message.token_count`
- [x] T008 实现 SQLite 存储 `src/storage.py`：建表、会话与消息 CRUD、基于 `data-model.md` 的 `Conversation.retention_expires_at` 执行到期清理
- [x] T009 [P] 实现统一 Provider 接口与能力矩阵 `src/provider/base.py`，覆盖 `data-model.md` 的 `ModelConnection.context_limit` 与 `ModelConnection.supports_stream`（必须为 true）
- [x] T010 [P] 实现 OpenAI 兼容流式 HTTP Provider `src/provider/http_provider.py`，不绑定厂商 SDK（宪法原则 II）
- [x] T011 实现 FastAPI 路由骨架、统一错误处理与输出过滤 `src/api.py`

**Checkpoint**: Foundation ready - user story implementation can now begin in parallel

---

## Phase 3: User Story 1 - 实时流式对话 (Priority: P1) 🎯 MVP

**Goal**: 用户发送文本消息后 2 秒内看到增量回复，可持续阅读并随时停止，已生成内容被保留。

**Independent Test**: 发送一条问题，确认 2 秒内出现首个可见内容且持续追加；点击停止后确认内容保留并标记为中断。

### Tests for User Story 1 ⚠️

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [x] T012 [P] [US1] 编写 SSE 流式接口契约测试 `tests/contract/test_stream.py`，覆盖 `contracts/api.md` 的 delta/done/interrupted/error 事件格式
- [x] T013 [P] [US1] 编写端到端流式对话集成测试 `tests/integration/test_streaming_chat.py`（使用 mock provider，验证 FR-001~FR-004）
- [x] T014 [P] [US1] 编写上下文组装快照测试 `tests/unit/test_context.py`，锁定 `data-model.md` 的 `ContextWindow.strategy` 与 `ContextWindow.token_budget`

### Implementation for User Story 1

- [x] T015 [P] [US1] 实现上下文组装器 `src/context.py`，按确定规则裁剪并产出 `data-model.md` 的 `ContextWindow.system_prompt_version`、`ContextWindow.included_message_ids`、`ContextWindow.truncated`、`ContextWindow.strategy`（FR-012）
- [x] T016 [US1] 实现对话业务编排 `src/service.py`，管理 `Message.status` 的 streaming → complete/interrupted 转换（depends on T007, T008）
- [x] T017 [US1] 实现 `POST /api/conversations/{id}/messages` SSE 流式响应 `src/api.py`，推送 delta/done 事件
- [x] T018 [US1] 实现 `POST /api/messages/{id}/stop` `src/api.py`，将 `Message.status` 置为 interrupted 并保留 `Message.content`
- [x] T019 [US1] 实现对话界面与流式渲染 `web/index.html`、`web/app.js`（发送、增量显示、停止按钮）
- [x] T020 [US1] 实现 `GET /api/config/status` `src/api.py`，只返回配置状态与模型标识，禁止返回凭证

**Checkpoint**: At this point, User Story 1 should be fully functional and testable independently

---

## Phase 4: User Story 2 - 多轮上下文对话 (Priority: P1)

**Goal**: 同一会话内追问可引用历史，会话之间上下文隔离，接近上限时裁剪并告知用户且保留完整历史。

**Independent Test**: 先说明自定义信息再追问验证引用；新建会话问相同问题确认不串扰；构造超长上下文确认告知且历史完整。

### Tests for User Story 2 ⚠️

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [x] T021 [P] [US2] 编写会话消息列表契约测试 `tests/contract/test_conversation_messages.py`，覆盖 `GET /api/conversations/{id}/messages`
- [x] T022 [P] [US2] 编写多轮上下文与会话隔离集成测试 `tests/integration/test_context_continuity.py`（mock provider）

### Implementation for User Story 2

- [x] T023 [US2] 在 `src/service.py` 实现历史消息组装与会话隔离，按 `data-model.md` 的 `Message.conversation_id` 过滤上下文（FR-005/FR-006）
- [x] T024 [US2] 在 `src/context.py` 与 `src/api.py` 实现裁剪告知 notice 事件，依据 `data-model.md` 的 `ContextWindow.truncated`；完整历史不删除（FR-012）
- [x] T025 [US2] 在 `src/service.py` 实现用户消息长度校验，依据 `data-model.md` 的 `Message.content` 上限 4000 字符，超限拒绝并提示

**Checkpoint**: At this point, User Stories 1 AND 2 should both work independently

---

## Phase 5: User Story 3 - 会话历史与管理 (Priority: P2)

**Goal**: 用户可以创建、查看、切换会话；标题由首条消息自动生成且可修改，列表按最近活动排序。

**Independent Test**: 创建两个会话分别对话，确认列表按 `updated_at` 排序、切换后上下文独立，标题自动生成且可修改。

### Tests for User Story 3 ⚠️

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [x] T026 [P] [US3] 编写会话 CRUD 契约测试 `tests/contract/test_conversations.py`，覆盖 GET/POST/PATCH 接口
- [x] T027 [P] [US3] 编写会话切换与标题生成集成测试 `tests/integration/test_conversation_management.py`

### Implementation for User Story 3

- [x] T028 [US3] 实现 `GET /api/conversations` 与 `POST /api/conversations` `src/api.py`，按 `data-model.md` 的 `Conversation.updated_at` 倒序返回，使用 `Conversation.title`（FR-007）
- [x] T029 [US3] 在 `src/service.py` 实现 `Conversation.title` 的自动生成规则（取首条用户消息），保持 1-200 字符约束（FR-015）
- [x] T030 [US3] 实现 `PATCH /api/conversations/{id}` `src/api.py`，修改 `Conversation.title` 并校验 1-200 字符
- [x] T031 [US3] 实现会话列表与切换界面 `web/index.html`、`web/app.js`

**Checkpoint**: All user stories should now be independently functional

---

## Phase 6: User Story 4 - 中断与异常恢复 (Priority: P2)

**Goal**: 模型服务不可达、超时或流式断开时，5 秒内给出明确提示并可重试；用户可主动停止。

**Independent Test**: 模拟服务不可达确认 5 秒内错误提示与重试；生成中停止确认内容保留；断流确认标记异常。

### Tests for User Story 4 ⚠️

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [x] T032 [P] [US4] 编写错误与中断事件契约测试 `tests/contract/test_error_events.py`，覆盖 `contracts/api.md` 的 error/interrupted 事件
- [x] T033 [P] [US4] 编写异常恢复集成测试 `tests/integration/test_recovery.py`（mock 失败 provider）

### Implementation for User Story 4

- [x] T034 [US4] 在 `src/provider/http_provider.py` 实现调用超时与错误映射，覆盖服务不可达、超时、无效响应（FR-010）
- [x] T035 [US4] 在 `src/api.py` 实现 SSE error/interrupted 事件，将 `Message.status` 置为 failed/interrupted 并保留 `Message.content`（FR-011）
- [x] T036 [US4] 在 `web/app.js` 实现错误提示与重试入口，5 秒内可见
- [x] T037 [US4] 在 `src/config.py` 与 `src/api.py` 实现凭证缺失或失效时的配置指引，不暴露错误细节为对话内容

**Checkpoint**: All four user stories are independently functional

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: Improvements that affect multiple user stories

- [x] T038 [P] 按 `specs/001-llm-chat-streaming/quickstart.md` 执行端到端验证，覆盖 SC-001 至 SC-008
- [x] T039 [P] 补充 `tests/unit/` 单元测试：存储、配置加载、日志脱敏、输出过滤
- [x] T040 安全审查：确认日志与响应无凭证值、无 `Message.content` 正文，持久化前完成脱敏
- [x] T041 宪法合规自检：逐条核对五项原则与两项约束，记录偏差

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies - can start immediately
- **Foundational (Phase 2)**: Depends on Setup completion - BLOCKS all user stories
- **User Stories (Phase 3+)**: All depend on Foundational phase completion
  - User stories can then proceed in parallel (if staffed)
  - Or sequentially in priority order (P1 → P2)
- **Polish (Final Phase)**: Depends on all desired user stories being complete

### User Story Dependencies

- **User Story 1 (P1)**: Can start after Foundational (Phase 2) - No dependencies on other stories
- **User Story 2 (P1)**: Can start after Foundational (Phase 2) - Depends on US1 的流式接口契约，但可独立测试
- **User Story 3 (P2)**: Can start after Foundational (Phase 2) - May integrate with US1/US2 but should be independently testable
- **User Story 4 (P2)**: Can start after Foundational (Phase 2) - Depends on US1 的中断语义，但可独立测试

### Within Each User Story

- Tests (if included) MUST be written and FAIL before implementation
- Models before services
- Services before endpoints
- Core implementation before integration
- Story complete before moving to next priority

### Parallel Opportunities

- All Setup tasks marked [P] can run in parallel
- All Foundational tasks marked [P] can run in parallel (within Phase 2)
- Once Foundational phase completes, all user stories can start in parallel (if team capacity allows)
- All tests for a user story marked [P] can run in parallel
- Different user stories can be worked on in parallel by different team members

---

## Parallel Example: User Story 1

```bash
# Launch all tests for User Story 1 together:
Task: "Contract test for SSE events in tests/contract/test_stream.py"
Task: "Integration test for streaming chat in tests/integration/test_streaming_chat.py"
Task: "Context snapshot test in tests/unit/test_context.py"

# Launch all independent models for User Story 1 together:
Task: "Implement context assembler in src/context.py"
Task: "Implement entities in src/models.py (foundational, already complete)"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL - blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: Test User Story 1 independently
5. Deploy/demo if ready

### Incremental Delivery

1. Complete Setup + Foundational → Foundation ready
2. Add User Story 1 → Test independently → Deploy/Demo (MVP!)
3. Add User Story 2 → Test independently → Deploy/Demo
4. Add User Story 3 → Test independently → Deploy/Demo
5. Add User Story 4 → Test independently → Deploy/Demo
6. Each story adds value without breaking previous stories

### Parallel Team Strategy

With multiple developers:

1. Team completes Setup + Foundational together
2. Once Foundational is done:
   - Developer A: User Story 1
   - Developer B: User Story 2
   - Developer C: User Story 3
   - Developer D: User Story 4
3. Stories complete and integrate independently

---

## Notes

- [P] tasks = different files, no dependencies
- [Story] label maps task to specific user story for traceability
- Each user story should be independently completable and testable
- Verify tests fail before implementing
- Commit after each task or logical group
- Stop at any checkpoint to validate story independently
- Avoid: vague tasks, same file conflicts, cross-story dependencies that break independence
