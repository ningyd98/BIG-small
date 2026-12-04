# Standard-07 联合监护夹具 stderr 管道修订

GPT-6.2 Astra · 仅计划

1. 首次真实无业务联合资格在放行前退出，completed_samples=0，outer_exit=-15。独立同拓扑冻结取证表明三进程fd2均继承宿主同一普通文件，O_WRONLY、dev66309/inode63580429、mount33。首试无逐fd记录，第二试不能冒充首试的逐fd观测；原夹具确实把worker.stderr句柄直接传给Popen，扫描器对同设备scratch外可写文件的拒绝合理。

2. 仅派生新私有check_standard07_joint_monitor夹具。Popen保留stdin/stdout PIPE，把stderr改为单独PIPE；父进程独占worker.stderr输出文件，不继承给child或后代，明确close_fds、不传额外写fd。封存旧失败和observer、gate、watchdog、scanner原SHA，使用新唯一控制目录，不修改业务runner或安全策略。

3. 父进程分别有界收集两个流，从子进程启动即排空直到两路EOF。每路上限8MiB、每次限块，正常语义仍为stdout只有既定linked/retired屏障消息、stderr空。单一读者负责每个pipe，保持跨块行缓冲与既有行长/数量限制；不要让communicate与后台reader争抢数据或无界缓存。以独立受限drainer及有界屏障队列，或按单调时钟deadline优先处理的非阻塞轮询实现；不在采样关键路径做无界while-read、阻塞落盘/fsync或等待另一流。超限、队列满、畸形/额外行、读或写错误、EOF缺失、wait超时均留字节数/摘要/原因并安全终止，保留有界raw。父实际wait、两路EOF与drainer结束分别记录。

4. 小型无业务正反控先验证非空双流内容逐字、长行分块、管道容量以上同时输出、公平收集、超限、提前EOF/extra行、子进程异常时原信号与wait。真实联合对照保留原负控：继承同设备可写普通fd2时必须被拒；新PIPE用 /proc fd2 的管道类型和实际fd身份确认，没有开放额外宿主写面。不得放宽同设备文件规则。沿原gate先冻结验证再release；原SQLite WAL/仅映射删除对象、241文件/至少268条目、四任务及20轮计费全部成立，所有round-trip和相邻完成gap均≤100ms。压力流测试与正常空stderr区别标记。核20轮及收尾父wait、双流EOF、真实退出0，独立两次冷读。

5. 权限和预算沿父轮。仅在真实无业务联合控制通过后才能记录联合资格；若收流导致超时、stderr非空或出现未证明的fd，保存新失败并暂停，不继续原业务。Standard-07两个冻结测试、六个reset分支与最终覆盖均须后续独立执行。本次只写计划。

## 输入 SHA256

- fa571c3eee3d76e1fe7a29b882ac0cafff74771e33e80fda935f81d0f48d59cd  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-joint-monitor-control-01/failed.json`
- a333b5e4e3eb4ba0e8330bc8c65e51aa392a16c73c206f4c48756eec2399aacf  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-joint-monitor-inherited-stderr-01.json`
- 6eb3188650e796b367b3c0ef71826814640b8bfc9344531dd8780c6af73ca0cd  `/tmp/bigsmall-standard10-bounded-driver-01/check_standard07_joint_monitor.py`
- e94dda76eba0c477e9862f06f6d0269b30076d203d316d92e6609c2478b2ced1  `/tmp/bigsmall-standard10-bounded-driver-01/standard07_quiescent_monitor.py`
- 32b49eae6628be2af9bd81841fd5f91258c874fe76202270beb5fe0d2dfcdd6a  `/tmp/bigsmall-standard10-bounded-driver-01/standard07_scope_entry.py`
- a2f9669b9a74c46f1aa7717ab53c64d92103dac9c26decb70ef680797fb27d28  `/tmp/bigsmall-standard10-bounded-driver-01/standard07_scope_references_v3.py`
- cf52954e7c9a6f16dd93171eefcaf42584c7940711adc4345082750b385102ef  `/tmp/bigsmall-standard10-bounded-driver-01/standard14_disk_watch.py`
- de9d6c9aaed14fcf6f8644e780a6dd6f2b8f188cd863f76a9b511af9f4693929  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-current-5192-standard07-quiescent-observer-20261204/plan.json`
- 95e9d84ced12dec055e278ac4bcc5f6a983f4e684faed7da36472a1183e29511  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-current-5192-standard07-freeze-sampling-latency-20261204/plan.json`
