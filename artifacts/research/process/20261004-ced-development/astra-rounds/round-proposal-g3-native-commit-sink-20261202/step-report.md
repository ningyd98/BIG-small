# G3 原生证据门的提交时钟与动作留证

当前视觉入口可接受可选的私有采集器。原 native 验证和后续 worker 复校使用同一实际 UTC 值，附上该次 UTC 读取的单调时钟两端、实际观测、动作契约、条件、校准、步和判定。worker 时段继续使用其 original requirement。采集关闭时沿同一原门只读原有 UTC。采集开启时只在内存追加有界记录，结束后由调用方排他封存，记录逐条串接 SHA256。超出记录上限、校验无法完成或空记录均不构成可用证据。文件只供私有复核。

89 项原生验证、盲回放及真实 SQLite 软件路径回归通过，另有 23 项原 pilot worker 和采集接口定向回归通过。两组有重叠。测试 4.99 秒取得 UNKNOWN、5.01 秒取得 INVALID，均零派发并安全停止。独立读器从两份各自封存的软件记录复算原门，两次结果相同，截断的有界记录拒绝。worker 集成夹具核对三次 CLOUD_RETURN 读帧与同一持久 job/run 的序列。源码原有两条超长行规则报告与 HEAD 相同。

本轮没有当前入口的实拍机会或正式 G3 新增。历史 MOVE_ABOVE 仍缺本接口的精确时标。当前接线改变端侧源码摘要，需要先由正常角色探针取得新来源，再进行单一独立开发作业。[方案](plan.md) · [夹具初失与复验](../round-proposal-g3-native-commit-test-fixtures-20261202/step-report.md) · [真实资格计划](../round-proposal-g3-native-commit-live-role-20261202/plan.md)
