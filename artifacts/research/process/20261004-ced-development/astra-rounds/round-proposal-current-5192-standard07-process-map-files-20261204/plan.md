# Standard-07 冻结采样的进程映射路径

GPT-6.2 Astra · 仅计划

1. 已封存的无业务控制退出1。原调用方把 leader=/proc/2346218/task/2346218 传入 maps()，在其下打开 map_files/7ae4a8b98000-7ae4a8ba0000 得 ENOENT。独立观察证实本机进程根有 maps/map_files，线程根有 maps 但无 map_files 目录；两个根的 fd/fdinfo 目录均存在。首次漏掉线程独立WAL或映射的预期RED和该次意外错误分别保留。尚无本次资格通过回执。

2. 仅在新的私有候选修正调用方：对每个已冻结的线程组 leader PID，调用 census.maps(process, tasks[leader][1])，其中 process 明确为 /proc/<TGID>；继续对每个实际TID按任务自身namespace读取 /proc/<TGID>/task/<TID>/fd 及 fdinfo。Linux线程组成员共享虚拟地址空间（CLONE_THREAD要求共享mm），因此每TGID遍历一次maps即可；线程共享mm不保证始终共享fd表。不同TGID即使可能共享mm也分别复核，并按已验证对象身份去重，不凭路径或VMA数重复计费。保留leader的start_tick和真实mount namespace双向绑定；若不同线程挂载视图使文件来源无法唯一核实，严格拒绝。

3. 先静态比较新旧候选，确认只修正mapping的proc根，冻结判定、cgroup成员双读、PID/TID start_tick、命名空间核验及逐线程FD代码不变。记录每个实际TGID与所读取根；缺失leader、进程退出、PID替换、权限不明或前后集合不等均拒绝。修正后进程根map_files若仍ENOENT，保留真实路径与errno并停止，绝不视为无映射。EPERM只在父方案已批准的证据链下可用同一scratch事前固定且始终保留的fd，按dev/inode、合法挂载和实际fstat逐项证明；未知映射或无法归属则失败。不得扩大系统权限。

4. 先重现原错误路径作为无业务RED，再在合法独占scope运行已冻结240个普通文件、线程分离fd表、SQLite WAL和mapping-only的同一bwrap/ext4控制。冻结确认frozen=1后先记录成员与各自身份，查线程专属WAL与仅映射对象；独立真值证明两对象均找到，逻辑/块按唯一inode计算。核冻结前后成员/身份稳定，解冻frozen=0及实际wait。负控须覆盖省掉非leader FD、未事前固定的EPERM映射、正确路径的ENOENT、错start_tick/namespace/来源、同对象FD+mapping双计和冻结时限；未知均拒绝并受控解冻。完整原错误和新的各阶段回执分别封存。独立两次冷读要求一致。

5. 本轮仅修无业务资格观察器。成功后仍须父计划全部真实冻结/解冻、100ms gap、磁盘阈值与额度、租约及故障回收控制，再另按父轮启动两原节点并核六个reset分支、JUnit与wire；此次无业务控制不得替代实际节点或改变覆盖数。

## 输入 SHA256

- 60f11b39eaf5afb3c6733da2638a7f90428f2af60ff3b59c2d07384eb3698631  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-frozen-census-map-files-path-failure-01.json`
- b0e81caa942ca49f20d357b6fa8d0fea54aa67a8464fe98841dd3cb1a6df47f6  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-deleted-mapping-control-01.json`
- 2c2c7644b2ce467eae0f831fa3d8d6956786842a35eff4748904062e4ad38463  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-wal-identity-real-control-01.json`
- 7f0422e4d750d47ceb52cdcaba3f17add6eeb3ab6804a696ce58525e5e268d03  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-current-5192-standard07-quiescent-observer-20261204/plan.md`
- de9d6c9aaed14fcf6f8644e780a6dd6f2b8f188cd863f76a9b511af9f4693929  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-current-5192-standard07-quiescent-observer-20261204/plan.json`
- 824f1395d733bb6bcf55872d8b4d6203877716437c5cdc34ef200c59033a9a07  `/tmp/bigsmall-standard10-bounded-driver-01/check_standard07_scope_accounting.py`
- 1af8b3aea3b518e6ec402b5d161de401a6236011f5712efd0520880c1cb203fa  `/tmp/bigsmall-standard10-bounded-driver-01/probe_standard07_deleted_mapping.py`
- a3c5d33873e3419e05ae9fca5091fcd0a106aac0b2a6dbf62b2f39d31e0c8ee4  `/tmp/bigsmall-standard10-bounded-driver-01/standard07_frozen_references.py`
- e97c183b1fb09341907b8492bbd4c12590d25f12b526b29884007723b57b1651  `/tmp/bigsmall-standard10-bounded-driver-01/standard07_scope_references.py`
