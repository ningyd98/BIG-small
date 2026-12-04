# G3 PLAN 丢包后归属超时的原件读回

回合记录的终止码为 `WORKER_RUNTIME_SOURCE_INVALID`。外层 `owner.check_active()` 超过 120 秒作业时限，SQLite 按 `RUNNING → TIMED_OUT` 结束唯一 attempt，并在租约自然到期前主动释放。两个 SQLite 原件均通过完整性检查。`owner.check_active()` 位于命令明细与故障明细写入前，两份文件因此缺失。原请求成本已结算，但证据未保存工作线程结果实际出队的时刻，无法定位哪次同步等待回调挡住了返回。

操作账本的 1,416 次积分连续。回合物理判分覆盖第 120 至 1,416 步的 1,297 个样本。末步保护停机记录成功，记下两个 `COMMAND` 及其一项嵌套 `CONTROL`。该顺序与历史源码的保持当前关节、急停及停止控制一致，具体命令参数缺原件。保护停止后零积分。对原样本重跑原物理判分得到同一结果，物块在目标区外，抬升未达阈值，放稳 0 秒。

两个独立进程从原目录和本机存档分别核对 705 项 SHA256、两份数据库、31 个记录器声明文件与请求原字节，结果逐字一致。删去一条中间物理样本后，原判分器返回 `NONCONTIGUOUS_EVIDENCE`。[冷读结果](../round-proposal-g3-bound-raw-transport-20261204/verification.public.json)
