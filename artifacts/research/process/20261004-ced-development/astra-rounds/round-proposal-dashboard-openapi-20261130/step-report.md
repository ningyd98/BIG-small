# Dashboard API 生成一致性

独立快照中的原有 OpenAPI 与现有后端模型不同。103 条端点定义相同，差异为 1 个发布状态模型和 8 个既有模型的附加字段。使用项目锁定工具重生成两份派生文件，SHA‑256 与 Astra 预计的值一致。暂存后原样执行 `npm run api:check`，再次生成字节相同，退出 0。

格式、类型、lint、构建均通过。第一次 Vitest 执行中一项在原 5 秒限内超时，另 53 项通过。保留原失败日志和哈希，保持源文件、用例、门限和命令一致直接复验后，54 项全部通过。

[原始 API 比较失败](evidence/api-check.txt) · [复验回执](verification.public.json) · [Astra 计划](plan.md)
