# Standard‑07 自然退出后的 cgroup 回收

## 原始事实

04 同锁满载 20 轮通过，最大间隔 64.291 ms，三库前后相同。正控 outer=0、双 EOF、stdout 196 B、终态一个普通文件 3 B；8 MiB 单件控制通过。run_standard07_quiescent_scope_v2.py:86–89 在 wait 后只读一次 owner.events()。报错说明返回了不满足断言的状态；原值未记录，不能区分活后代、冻结或瞬时回收。04 无业务目录，两项原 pytest 均未启动。保留原输出和失败归属。

## 先取证

新无业务输出根运行原正控，同 bwrap、systemd --collect、磁盘与租约。启动时固定 unit/InvocationID、cgroup 的 mount/dev/inode 和目录 FD、events FD、leader pidfd/start_tick；冻结时固定成员 pidfd、核后代 cgroup。记录最后 thaw 实证、最后运行采样、父 wait 开始/返回/退出码、每次原始 events、成员/子组及 pidfd readiness、双 EOF 和路径移除的 CLOCK_MONOTONIC 时标。对已打开 events FD 使用可验证的重新定位/读取，保留原始 errno，并同时核同路径是否仍指向原组。依时间轴区分短暂无冻结清退、仍活后代和意外 freeze。独立两次正控，另造有限迟退后代与超过预算后代、frozen=1、同名替代、活 pidfd 时路径消失、读错及历史缺失负控。仅当真实瞬态与可判拒路径可复核，才实施窄修订；否则保持阻塞。

## 自然回收判据

只在自然 wait 成功、已证本轮解冻且 watchdog 空闲时进入新私有 host runner 分支。有限等待从真实 parent wait 返回时刻算起，上限为 min(750 ms, 原墙钟剩余量)，以短轮询或事件通知记录时间。每次先复核同组身份、成员及是否新增/迁移；frozen=1 或身份不明、替换、读错立即失败。对仍 populated 的已归属后代持续监护至限，保留原 100 ms 监护责任和写入/容量防护；若不能持续保证则立即止损。只有锚定原组实读 frozen=0/populated=0 可按正常路径签收。若 --collect 抢先移除，必须另记 removed_after_exit，证明退出前原组身份、最后真实 thaw、完整成员与子组闭包（无后续 fork/迁移盲区）、全部固定 pidfd 的内核退出和真实父 wait，加上原组已移除且无同名替换；有任一缺口即拒绝。不将 ENOENT 或空读编造为两个零。保留原处置期限，异常回收只针对已证明自有 scope，独立记录信号/解冻/实际退出。原 G43 成员归属和终态证据原则继续适用。

## 限定修改与验证

只派生新的私有宿主 runner 和匹配的只读验收器，冻结新 SHA；生产、worker、产品磁盘闸门和测试保持冻结。先用原单读行为及真实迟退受控样本做 RED，再以同条件核新回执，负控不能签收。冷读两次确认时间顺序、超时拒绝、原值、成员与归属、父 wait、完整有界双流，以及自然与强制回收分类。超期后才见空组仍记超期失败。未复现 04 的具体原值不得追认原因为延迟。

## 下一次资格与业务

仅在上述验证通过后启用全新 standard07-real-disk-retest-development-05 与 qualification-05、空私有 ext4 scratch，三库见证唯一 disk07-05-before/after。复核父计划全部输入及两组独立资格，在同一独占 lease 内重跑前置、20 个未插桩满载样本（每次≥4进程/19任务/242 FD/914 VMA，≤100 ms），真实 8 MiB 正控与 48 MiB 达线/64 MiB 上限、≤750 ms 回收。30 GiB 总量、10 GiB 保底、256 MiB 波动、产品真实 32 GiB 门、4 GiB cgroup 零 swap、1800 s 墙钟含冻结照原执行。所有前置自然验收才可执行原有序两节点一次。六分支原件、真实 JUnit 与 phase、双流、双层退出、前后三库及两冷读全部齐备才更新节点归账。04 单独保留为前置失败。

## 输入 SHA‑256

- `a2edbd50d3130246a0ce5e63d8c4883a137e81311e1c1bf1076f556770d09b42`  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-real-disk-retest-development-04/workflow-failure.json`
- `8a720de5d70e820d5f82b7da6a57df6ce58390a45bad3c095615f99b57402bcb`  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-real-disk-retest-development-04/control/outer-wait.json`
- `d4b14a7be04f2059712f8c09b32ed8bf522309f5d7d2e0c6b89dc8316f2a057a`  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-real-disk-retest-development-04/control/disk-watch.jsonl`
- `c1c349ee6d99f3a8b3d12dfffd745cdf155b7e8f00f5afe38ef8a0bb8a1eba5c`  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-real-disk-retest-development-04/control/wire.bin`
- `ae93bdb5ab13a07e6680c1d9ebae37bff8cf77f81f170728e38a6031193af70a`  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-real-disk-retest-development-04/git-before.json`
- `ae93bdb5ab13a07e6680c1d9ebae37bff8cf77f81f170728e38a6031193af70a`  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-real-disk-retest-development-04/git-after.json`
- `b6fc0954e5878c230c8976005a43298f8ba9863a25df45dcb6816a4c4a006613`  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-real-disk-retest-development-04/admission.json`
- `f90b20fcef4755ab99ec11a62f943d2a51565e856e20552bb3479bf12ffc05a9`  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-real-disk-retest-qualification-04/verified.json`
- `8b258cb18360d0e682a036478651a6df1447eb05ef8bbff36ad3ad7e60e7908c`  `/tmp/bigsmall-standard10-bounded-driver-01/run_standard07_quiescent_scope_v2.py`
- `f48c1b35d29fcb3549d05bf7e46c6c4d01b8cdc9f808a6caa63ad90317a2e9a2`  `/tmp/bigsmall-standard10-bounded-driver-01/standard07_quiescent_lifecycle_v3.py`
- `a62bf6aa90d7694acf11f51a7fd88ddfc5d3240ecca2bfa749fe9ea40f4fd37c`  `/tmp/bigsmall-standard10-bounded-driver-01/standard07_terminal_streams.py`
- `fa481eb808ec9fb16b0d839382a5afa8c4236f28975e7bc5dde7295a10db9b0c`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-current-5192-standard07-quiescent-retest-04-20261204/plan.json`
- `a6018bb50d0ce6e04dfe6268df86e80fe418d9df2788d5afd352c25f08e62611`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-current-5192-standard07-watchdog-reaped-cgroup-20261204/plan.json`
