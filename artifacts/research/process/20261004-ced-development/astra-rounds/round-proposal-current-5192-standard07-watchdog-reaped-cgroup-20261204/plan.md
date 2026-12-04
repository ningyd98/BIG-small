# Standard-07 看门狗回收已删除 cgroup

GPT-6.2 Astra · 仅计划

1. 真实无业务watchdog退出1，stdout空，recover在SIGTERM及条件解冻调用点之后等待populated=0时原scope路径ENOENT，/proc身份比较仍等于注册值而拒绝。回执未证明冻结解除完成、原PID是Z、scope已干净终止或实际父wait。独立 /usr/bin/true 实验仅证明退出后未wait的僵尸可以同时有可读pidfd和可读取的/proc/stat；禁止追认旧失败。

2. 仅新私有生命周期观察器及无业务资格用例。Popen返回即pidfd_open，登记其真正含义（systemd-run外层进程或scope内leader不能混用）；必要时分别固定两个pidfd，核前后PID/start_tick、pgrp、unit、boot ID、cgroup dev/inode/mount、进程成员和单调时刻。传递同一已固定pidfd给独立watchdog，禁止消失后凭数字PID重开。锚定group目录fd和预开events fd，双核身份。每次操作前验证仍为同一unit，换inode、时间倒序、不同cgroup或不明错误均拒绝，禁止对替代进程/目录发送信号。

3. 优先真实读取锚定cgroup.events的frozen和populated。在同机 --collect 小scope上单独验证目录删除后，预开events fd能否seek/read获得有效状态；保留实际字节及ENOENT/ENODEV/EOF等。持有fd只保证引用原对象，不能单凭持有即推断值。能读到populated=0时标记observed_empty，若明确读到frozen=0另记observed_thawed。绝不在ENOENT分支返回伪造的两个零。

4. 候选单独终态 scope_removed_after_exit 须同时满足：此前真实frozen=1、同scope SIGTERM回执与thaw操作的真实返回/先后时刻；原名称确实ENOENT且此前完整证实所有受控后代在同一不可逃逸scope、无成员迁出/单位替换；所有已固定必须退出的身份由原pidfd POLLIN证实（禁止以POLLNVAL或单用HUP代替），记录退出检测时刻。leader死亡本身不证明后代已退。若无真实populated=0，只有在本宿主实证原cgroup仅在空后自然删除、整个层级已消失且所有权/成员链闭合时允许报告该替代路径。/proc中同tick Z可佐证退出等待回收，非Z活PID、pidfd未报退出、丢成员或混淆命名空间立即拒绝。最终须由创建子进程的原父亲自wait并签收实际returncode；watchdog只签其观察，父再合并。不把scope删除报告作曾观察到thaw完成；原业务若要求继续运行，仍须在存活scope真实见frozen=0。

5. 无业务RED/GREEN沿现有测试另存新输出。覆盖正常冻结/解冻、watchdog超时、observer被杀、同一真实 --collect 先退出后延迟wait（显式看到Z+原pidfd就绪）、先wait后观测、真events=0分支、父先死留活子、错误inode/leader/pgrp、同名scope替换、提前消失仍活、错误poll事件、父wait丢失和超时。保留真实SIGTERM/thaw/退出顺序、PID身份/冻结证据及各段耗时；<=0.75s恢复与原100ms采样门不变。无法确认时fail closed并按原既有身份安全回收，另录失败，绝不以测试期望的非零退出代替真实回执。双独立冷读须分别判别正常解冻、已证空、已删除退出和未知。修复通过只签看门狗软件资格，性能候选独立推进；不启动Standard-07原用例、不改变现有覆盖。

## 输入 SHA256

- f4375e5bdd995736f24cd5d56585e409997b1eb27fa52650808b579b67a7b39f  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-freezer-deadline-failure-01.json`
- 34c056e5b6e689f7a6fa9d021d4eb88fc9853bfff0c7b562da8d62108f5306fc  `/tmp/bigsmall-standard10-bounded-driver-01/standard07_quiescent_lifecycle.py`
- e543e91219d0c7d22fb5a7d6e0b586cc07b555613c06d191cea189c7415c4116  `/tmp/bigsmall-standard10-bounded-driver-01/check_standard07_quiescent_lifecycle.py`
- ade8ee2679f3204158f44424913f02166caa53352d4c95d0afeb91fd25efc947  `/tmp/bigsmall-standard10-bounded-driver-01/probe_standard07_freezer_watchdog.py`
- de9d6c9aaed14fcf6f8644e780a6dd6f2b8f188cd863f76a9b511af9f4693929  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-current-5192-standard07-quiescent-observer-20261204/plan.json`
- 95e9d84ced12dec055e278ac4bcc5f6a983f4e684faed7da36472a1183e29511  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-current-5192-standard07-freeze-sampling-latency-20261204/plan.json`
