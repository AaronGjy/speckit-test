<!--
Sync Impact Report
- Version change: unversioned template → 1.0.0
- Modified principles (template slots → final titles):
  - PRINCIPLE_1_NAME → I. 对话优先架构
  - PRINCIPLE_2_NAME → II. 模型供应商可替换
  - PRINCIPLE_3_NAME → III. 上下文与状态治理 (NON-NEGOTIABLE)
  - PRINCIPLE_4_NAME → IV. 测试先行 (NON-NEGOTIABLE)
  - PRINCIPLE_5_NAME → V. 可观测性与流式可靠性
- Added sections:
  - 数据与模型安全约束
  - 开发工作流与质量门禁
- Removed sections: none
- Follow-up TODOs:
  - TODO(RATIFICATION_DATE): 用户未提供首次采纳日期，需补充后移除本标记。
-->

# 大模型对话项目 Constitution

## Core Principles

### I. 对话优先架构
所有业务能力 MUST 围绕会话（conversation）与消息（message）两个核心实体组织。
新增功能 MUST 可表达为对话交互，否则需在规格中书面说明例外理由。会话边界 MUST 显式
定义，禁止跨会话共享未授权上下文。

理由：对话是本项目唯一的交付界面，领域边界不清会导致上下文泄漏与功能碎片化。

### II. 模型供应商可替换
模型调用 MUST 经由统一 provider 接口，业务代码禁止直接依赖单一厂商 SDK。切换 provider
MUST 无需修改对话业务逻辑；每个 provider MUST 声明上下文上限、流式与工具调用能力矩阵。

理由：模型迭代快，绑定具体厂商会把替换成本扩散到全部业务代码。

### III. 上下文与状态治理 (NON-NEGOTIABLE)
上下文组装 MUST 确定且可审计：token 预算、截断策略、系统提示词版本 MUST 记录。会话状态
MUST 可持久化并可重放，禁止仅依赖进程内存。提示词模板 MUST 版本化，变更 MUST 附带回归结果。

理由：不可复现的上下文会使对话行为无法调试、无法追责。

### IV. 测试先行 (NON-NEGOTIABLE)
实现前 MUST 先完成测试：失败 → 实现 → 通过。涉及模型调用的单元测试 MUST 使用可重复的
mock provider，禁止依赖真实模型服务；上下文组装与提示词 MUST 有快照/契约测试。

理由：模型输出具有随机性，只有隔离外部依赖才能稳定守护行为契约。

### V. 可观测性与流式可靠性
每次模型调用 MUST 记录结构化日志：模型标识、耗时、token 用量、错误类型，日志禁止含消息
正文。流式输出 MUST 支持客户端中断、超时与错误恢复，禁止静默丢弃已生成内容。

理由：对话故障多发生在流式链路，缺少观测会把问题变成不可诊断的黑盒。

## 数据与模型安全约束

- API 密钥与会话令牌 MUST 来自环境变量或密钥管理服务，禁止写入代码、提示词或日志。
- 用户消息与模型输出在持久化前 MUST 完成敏感信息检测与脱敏。
- 标记为禁止外发的数据 MUST NOT 进入任何发往外部模型的请求体。
- 模型返回内容 MUST 经过输出过滤后才呈现给用户。

## 开发工作流与质量门禁

- 每个功能 MUST 依次产出 spec、plan、tasks 制品，再进入实现与收敛。
- 提示词变更 MUST 附带变更前后对比与回归测试结果。
- 合并请求 MUST 通过单元测试、上下文快照测试与日志脱敏检查。
- 新增模型 provider MUST 提交能力矩阵与兼容性测试报告。

## Governance

本宪法优先于项目内其他开发约定；冲突时以本宪法为准。修订 MUST 通过 `/speckit.constitution`
提出，并记录变更原因、影响范围与迁移方案。版本遵循语义化版本：MAJOR 表示原则移除或重定义，
MINOR 表示新增原则或实质扩展，PATCH 表示澄清与措辞修正。所有审查 MUST 验证符合性，超出原则
的复杂度 MUST 有书面理由。

**Version**: 1.0.0 | **Ratified**: TODO(RATIFICATION_DATE) | **Last Amended**: 2026-12-09
