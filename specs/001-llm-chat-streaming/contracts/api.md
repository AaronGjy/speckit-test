# API Contract: LLM Chat Streaming

Base: 本地 HTTP 服务，单用户无认证。所有响应禁止包含凭证值。

## GET /api/conversations

返回会话列表，按 `updated_at` 倒序。

Response 200:

```json
[{"id": "...", "title": "...", "updated_at": "...", "status": "active"}]
```

## POST /api/conversations

创建新会话，初始上下文为空。

Response 201:

```json
{"id": "...", "title": "", "created_at": "..."}
```

## PATCH /api/conversations/{id}

Request: `{"title": "..."}`（1-200 字符）

Response 200: `{"id": "...", "title": "..."}`

## GET /api/conversations/{id}/messages

Response 200: 按时间正序的消息数组，字段包含 `id`、`role`、`content`、`status`、`created_at`。

## POST /api/conversations/{id}/messages

Request: `{"content": "..."}`。若存在 `streaming` 消息，先标记为 `interrupted`，
再创建用户消息与助手消息，随后返回流式响应。

Response 200: `text/event-stream`

SSE events:

| Event | Data | Meaning |
|-------|------|---------|
| `delta` | `{"text": "..."}` | 增量文本片段 |
| `notice` | `{"text": "..."}` | 上下文裁剪等提示 |
| `done` | `{"message_id": "...", "status": "complete"}` | 生成完成 |
| `interrupted` | `{"message_id": "...", "reason": "user_stop｜new_message｜disconnect"}` | 生成被中断 |
| `error` | `{"code": "...", "message": "..."}` | 服务不可达、超时或无效响应 |

## POST /api/messages/{id}/stop

Response 200: `{"message_id": "...", "status": "interrupted"}`

## GET /api/config/status

Response 200: `{"configured": true, "model": "...", "supports_stream": true}`

禁止返回 `api_key` 或 `base_url` 中的敏感部分。
