# Quickstart: LLM Chat Streaming

## Prerequisites

- Python 3.13（见 [research.md](research.md)）
- 可访问的 OpenAI 兼容流式模型服务与凭证

## Setup

1. 复制 `.env.example` 为 `.env`，填写 API key、base URL 与模型标识
2. 按 `pyproject.toml` 安装项目依赖
3. 初始化 SQLite 数据库（见后续 `tasks.md`）

## Validation Scenarios

1. 启动本地服务，在浏览器打开首页，确认 `GET /api/config/status` 显示已配置
2. 发送一条问题：确认 2 秒内出现首个可见字，且内容持续追加
3. 生成中点击停止：确认已生成内容保留并标记为 `interrupted`
4. 在同一会话追问：确认回复引用前文
5. 生成中发送新消息：确认旧回复被中断、新回复立即开始
6. 新建并切换会话：确认上下文不串扰，标题由首条消息生成且可修改
7. 模拟模型服务不可达：确认 5 秒内出现错误提示并可重试
8. 检查结构化日志：确认无凭证值与消息正文

## Expected Outcomes

覆盖 [spec.md](../spec.md) 的 SC-001 至 SC-008；完整接口事件定义见
[contracts/api.md](contracts/api.md)，数据字段见 [data-model.md](data-model.md)。
