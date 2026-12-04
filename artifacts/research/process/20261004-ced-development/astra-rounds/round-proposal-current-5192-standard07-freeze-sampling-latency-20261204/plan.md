# Standard-07 冻结采样时延归因与准入

GPT-6.2 Astra · 仅计划

1. 无业务源码v2采用进程根maps/map_files。新真实ext4/bwrap对照20轮均正确识别3进程4任务、16 fd、193 VMA、269条目/241可见普通文件，并计入线程专属SQLite WAL和只剩映射的文件合计57,344分配字节。writer自然0。20轮round-trip最小/最大为 140830058/147071825 ns；19个完成间隔有19个超过100ms，最大167134289 ns。当前证据通过身份/字节控制但不满足时限，两业务节点仍未运行。原控制每轮完成后sleep(.02)，其调度及空档属于完成间隔；即使全部省去，现有单轮仍超过100ms。

2. 先在同机新私有无业务输出中进行归因，按不重叠单调时段及计数记录：发freeze到frozen=1、冻结成员/线程双取、每namespace读/解析mountinfo、每线程fd/fdinfo、每TGID读取maps与筛选、逐VMA最深挂载选择、exact_path_identity与实际open/fstat、FD锚定目录遍历/删除pin合计、发thaw到frozen=0、两轮间sleep/调度与日志。记录各阶段调用数、挂载数、同dev VMA数、深度、fd/syscall数和未归类残余；嵌套时间只报告独占量。对照原版无probe与仅计时版AB/BA，量化观测扰动；冻结空操作反映固定成本，不当作完整证据。若未量得足以改变100ms结论的热点，仅报告实测及剩余差距。

3. 只在实测支持时试一项私有候选：现代码每次sample新建Census，每namespace的mountinfo已经只读一次；优化对象是对每个同设备非scratch VMA重复扫描table并用Path.is_relative_to求最长祖先。每次冻结/每个命名空间重建精确绝对POSIX分量到候选mount ID列表的索引，自完整路径向根逐分量查最深目标。沿原解码mountinfo的转义，防前缀相似名、路径别名、双斜线及点段导致归属漂移；不能证明等价的特殊输入走原严格核验或拒绝。重复目标/叠挂不可按迭代顺序任选，应拒绝或以实际打开对象的mnt_id核对同一可见挂载、设备、ro/写属性。host私有映射的窄例外和exact_path_identity维持。不得以路径字符串替代fd/inode核验、跨样本保留mount表或活身份。若fd/syscall/遍历才是热点，仅进一步测量，不削减扫描覆盖。

4. 独立比对每项旧/新选中mount及允许/拒绝、实际namespace/dev/inode和最终字节。正反控含根与深嵌套、只读与可写同设备、转义空格、名称前缀碰撞、同目标叠挂、同设备二级scratch挂载、错namespace、未知deleted映射、map_files EPERM时有效/无效pin、丢失非leader fd、错误TID/start_tick；发生歧义只能收紧或以内核实证解决。每轮重新核冻结成员集合前后一致，完整thaw确认。同两套真实作业负载、相同采样策略/20ms间隔与资源，独立交错AB/BA（每次不少于原20完整业务外样本）；至少达到原文件/任务/fd/VMA及相同双对象、同机mount密度。不用删除慢样本、替换真实VFS、改单调时钟或放宽100ms。

5. 验收取每个完整cycle以及连续完成到完成gap最大值，均须≤100ms；附起始与最后解冻、每次最大空档、freeze累计占用与原始时序，保留慢样本及异常，不能以均值/P95替代。用不带细粒度probe的实际候选确认收益。另测真实自有watchdog失败：freeze确认超时、observer异常/消失、thaw失败、PID复用、磁盘越界均要对精确scope发终止、解冻确认、待cgroup空并留父wait；独立核原阈值停止≤0.75s、未超64MiB。看门狗可并行开发，业务准入须同时具备两方面实证。全程沿原30GiB累计、10GiB保底、256MiB波动、32GiB生产门与互斥资源。控制未满足任一上限即保持暂停。即使通过，这一轮也只签无业务性能资格，业务03仍需父轮其余条件和真实两项/六分支/JUnit/双冷读。

## 输入 SHA256

- de29280fa6ed35887a5a4c78d0018ec32c0a200e6358e2f43b4ab6513cf91e11  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-frozen-census-green-01.json`
- 60f11b39eaf5afb3c6733da2638a7f90428f2af60ff3b59c2d07384eb3698631  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-frozen-census-map-files-path-failure-01.json`
- b0e81caa942ca49f20d357b6fa8d0fea54aa67a8464fe98841dd3cb1a6df47f6  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-deleted-mapping-control-01.json`
- 2c2c7644b2ce467eae0f831fa3d8d6956786842a35eff4748904062e4ad38463  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-wal-identity-real-control-01.json`
- 9f8260d9eb9b88c5461b0a6a61c15e47b4966b8c28bf6b99ae016d97658419cd  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-current-5192-standard07-process-map-files-20261204/plan.json`
- de9d6c9aaed14fcf6f8644e780a6dd6f2b8f188cd863f76a9b511af9f4693929  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-current-5192-standard07-quiescent-observer-20261204/plan.json`
- c2372096b96673445a35450022d4dc4d4843487dbc7ec3848ce09dcc64fc79eb  `/tmp/bigsmall-standard10-bounded-driver-01/standard07_scope_references_v2.py`
- 824f1395d733bb6bcf55872d8b4d6203877716437c5cdc34ef200c59033a9a07  `/tmp/bigsmall-standard10-bounded-driver-01/check_standard07_scope_accounting.py`
- a3c5d33873e3419e05ae9fca5091fcd0a106aac0b2a6dbf62b2f39d31e0c8ee4  `/tmp/bigsmall-standard10-bounded-driver-01/standard07_frozen_references.py`
- b8f6b9b28fc604d7bebdf3d20b2c55b89ba2422b21a128259707cb22086e928b  `/tmp/bigsmall-standard10-bounded-driver-01/standard07_disk_observer_v2.py`
- 1af8b3aea3b518e6ec402b5d161de401a6236011f5712efd0520880c1cb203fa  `/tmp/bigsmall-standard10-bounded-driver-01/probe_standard07_deleted_mapping.py`
