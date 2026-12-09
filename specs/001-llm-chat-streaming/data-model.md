# Data Model: LLM Chat Streaming

## Conversation（会话）

| Field | Type | Required | Notes |
|-------|------|----------|-------|
| id | text (UUID) | yes | 主键 |
| title | text | yes | 首条消息自动生成，用户可修改 |
| created_at | datetime | yes | UTC |
| updated_at | datetime | yes | 最近活动，列表排序依据 |
| status | enum | yes | active / archived |
| retention_expires_at | datetime | yes | created_at + 30 天（可配置） |

**Relationships**: 一对多 Message；删除会话时级联删除其消息。

**Validation**:
- `title` 非空，长度 1-200 字符
- `updated_at` >= `created_at`

## Message（消息）

| Field | Type | Required | Notes |
|-------|------|----------|-------|
| id | text (UUID) | yes | 主键 |
| conversation_id | text | yes | 外键 → Conversation |
| role | enum | yes | user / assistant |
| content | text | yes | 已脱敏的用户输入或模型输出 |
| created_at | datetime | yes | UTC |
| status | enum | yes | streaming / complete / interrupted / failed |
| token_count | integer | no | 模型调用用量记录 |

**State transitions**:
- assistant 消息：`streaming → complete`（正常结束）
- assistant 消息：`streaming → interrupted`（用户停止、新消息打断或连接断开）
- assistant 消息：`streaming → failed`（服务不可达、超时或无效响应）
- 新消息发送时，当前 `streaming` 消息先转为 `interrupted`（FR-014）
- user 消息始终为 `complete`

**Validation**:
- `content` 非空；用户消息长度 <= 4000 字符，超限拒绝并提示
- 同一会话内消息按 `created_at` 有序

## ModelConnection（模型连接配置）

| Field | Type | Required | Notes |
|-------|------|----------|-------|
| api_key | secret (env) | yes | 仅内存读取，禁止持久化 |
| base_url | string (env) | yes | 服务端点 |
| model | string (env) | yes | 模型标识 |
| context_limit | integer | yes | Provider 能力矩阵声明 |
| supports_stream | boolean | yes | 必须为 true |

**Validation**:
- 缺少必填项时启动失败并给出配置指引
- `api_key` 禁止写入数据库、日志与响应

## ContextWindow（上下文组装结果，非持久化）

- `system_prompt_version`: string
- `token_budget`: integer
- `included_message_ids`: list
- `truncated`: boolean
- `strategy`: string（记录裁剪规则）
