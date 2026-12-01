# Dashboard 接口描述生成复验

使用规范生成入口重生成 OpenAPI 与 TypeScript。两次生成字节一致。独立结构比较核对全部 103 个路径和所有组件，唯一变动是 `PublicationStatusView` 的说明。TypeScript 非注释 token 完全一致，唯一注释改动是对应 JSDoc。

隔离目录中类型检查与构建通过。控制台、研究和 RGB‑D 三组浏览器共 42 项通过，原可选 MuJoCo 项跳过。JUnit 的用例身份、状态及分组均与已核验的浏览器基线一致。

[Astra 计划](plan.md) · [前端复验清单](verification.public.json)
