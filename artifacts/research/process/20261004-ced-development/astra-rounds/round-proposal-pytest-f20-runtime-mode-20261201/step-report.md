# F20 SQLite 恢复探针完整交付

Phase 12 验证计划中符合 F20、S15、模拟后端和 Phase 11 运行器的组合显式选择 SQLite 恢复探针。该探针使用现有的 `LEGACY_PIPELINE` 软件输入，实际走租约获取、过期回收、同运行 ID 重跑和并发竞争。默认 RGB‑D 调用继续由原相机条件判定，错配运行不会取得探针输入。

候选的 Phase 12 完整模块 52 项通过，Phase 11 冻结模块 42 项以及 7 项新增匹配范围用例通过，共 101 个唯一节点。JUnit 中两个原失败用例均已通过。五份候选源码和测试按 SHA256 转入研发分支，根工作区的八项定向复验通过。

完整验证入口的 18 份 F20 回执逐一匹配实际 SQLite 摘要。PCSC、ETEAC 和 AUTO 各六份完成，每份均有租约过期恢复记录，竞争执行调用数均为一。回执仍标为软件验证，正式研究验收为 false。

原 RGB‑D 阻断、两次隔离软件读回、冻结队列历史状态及完整原始测试日志都保留。研发分支的回执只记录允许公开的来源摘要，数据库留存在本机。

[Astra 计划](plan.md) · [完整测试和源文件回执](verification.public.json) · [独立运行回执](native-receipts.public.json) · [先前 SQLite 读回](../round-proposal-pytest-f20-readback-default-20261201/step-report.md)
