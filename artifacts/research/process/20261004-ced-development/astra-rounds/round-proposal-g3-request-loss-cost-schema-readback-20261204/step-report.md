# G3 历史成本结构与物理判据复核

首个冷读进程在历史成本记录的 `input_tokens` 处触发 `KeyError`，工具回执 `a01c21`。独立 SQLite 与物理分段读回已通过数据库检查，在无参数构造 `CompletionCriteria` 时触发 `TypeError`，工具回执 `b66776`。两处问题均发生在读回工具中。

修订后采用历史 `RequestCost` 的 12 个实际字段，并沿用原回合的物体和目标区域参数。成本记录多字段、少字段两个负控均拒绝，删步负控也拒绝。两个隔离进程均退出 0，核验结果 SHA256 为 `b82bd9857d480eaf656e130d0b0a4d287ea67aecc5b20028d02a4e78c9e9e75c`。原件和已消费槽保留，未重新运行仿真。[最终核验](../round-proposal-g3-bound-raw-transport-20261204/verification.public.json)
