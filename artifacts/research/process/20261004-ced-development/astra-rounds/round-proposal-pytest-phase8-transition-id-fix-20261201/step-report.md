# Phase 8 模式切换身份复现

实验运行器按实验配置、任务和幂等键生成稳定的切换身份。普通模式服务的缺省身份仍为 UUID4。既有 SQLite 数据无需迁移，重启后相同幂等请求返回原记录，包含早期的随机身份。原安全边界、版本比较和事件哈希契约继续由相邻测试覆盖。

保留新增回归测试的首次结果，1 项按预期在第二个独立库的随机身份处失败，普通服务的 UUID4 检查通过。修复后，两个原失败节点及相邻回归共 53 项通过。改动的四个源码与测试文件通过 Ruff 格式及规则检查。最终 JUnit 的 SHA256 为 `cfc94b4b7cece3b29ae45cac19d63e27759d36e242f539bf4a40d3ad106a7de4`。

独立并发复验获得两组完整轨迹，分别为 34 和 38 条一致事件。四份实际 SQLite 均通过事务主键、审计行、请求及完整记录摘要读回。两组实际运行分别重叠 368 ms 与 364 ms。两组任务结果与历史摘要一致。

[故障定位](../round-proposal-pytest-phase8-reproducibility-20261201/step-report.md) · [Astra 计划](plan.md) · [独立读回](../round-proposal-pytest-phase8-readback-digest-20261201/step-report.md)
