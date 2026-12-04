# Standard‑07 第六次补测的串行资源准入

## 判决与复算

06 输出槽均不存在。RED 时真实 ext4 可用 161351868416 B；累计 resident=30184701952+63348736+141017088=30389067776 B，固定容量 1346371584 B，波动 268435456 B。旧 fresh pending=285212672 B（64+128+64+16 MiB），总额 32289087488 B，超 30 GiB 76832768 B。业务单段 pending=201326592 B（64+128 MiB），按旧快照仅余 7053312 B。这一余额尚须支付后续新留存；本轮认可分阶段重新核算的设计，没有批准立即启动。

## 先证明各阶段的上界

沿 current_budget(1 GiB) 实测原 baseline roots、current-5192-*、NEW 与 managed OUT，复核三个历史 Standard14 私有叶及所有 /tmp/bigsmall-disk07-* 的同设备实际分配。列出新增临时前缀、导出、日志、重复冷读与命令外输出，对未被既有扫描覆盖的根单列 inode 去重；已在 baseline 的 OUT 不再作为历史额重复加，但未来 OUT 写放大仍须预留。按每个实际 argv 枚举 tmpfs 限额、私有 ext4 scratch、stdout/stderr/wire 上界、解码副本、采样数/记录上限、metadata/文件系统块取整和写失败诊断，固定进程组与父输出器约束。历史平均或已封存字节不能替代最坏值。固定 1346371584 B 及原 256 MiB 波动始终足额计入；不得拿其中名义未用部分抵减新资源。前置只读产出逐阶段数值清单及可执行限额证明；未知写面、无界日志或无法证明总额即停在规划。

## 逐项收费

按原顺序在同一 lease 串行，预检、Git、native full-load、正向 8 MiB、错 MAC、提前 release、48 MiB threshold、最终业务和归档各自纳入。对每个非业务子阶段，初始候选可用完整 64 MiB scratch + 16 MiB 输出预留，仅当该阶段所有外部写面都有可证硬界且合计在此范围内；有额外输出或更大满载夹具按真实最高值加收，不套用旧 control 总额。多个同时存活的 writer/pipe/宿主副本在一个阶段求和。阶段进入条件为 fresh resident+固定容量+波动+该阶段新增全额≤32212254720，另独立遵守原物理 free floor、32 GiB 产品门、10 GiB 保底、inode/RAM/cgroup 限额。业务明确单独保留 64 MiB scratch + 128 MiB evidence，若还要额外写则加项；48/64/8 MiB 实测门不变。

## 释放与硬停

各阶段落盘退出、双 EOF、无未完成导出，确认原 scope 已空、pidfd 已退、挂载/打开的删除文件和临时匿名数据已释放，按现存 dev/inode 重新测 retained、OUT、物理余量后才取消上一段未使用的 reservation。完整原始材料永久计费；同一 lease 不等于自动回收。所有未解冻或待冷读/写出的物料持续留账，跨阶段并存费用求和。每阶段开始、结束和进入业务前冻结账单/时间、根清单和 SHA。先预测最小后续不可回避留存；若仅必留部分就超过 7053312 B 对应的实测业务余量，在允许独立预检的范围外不再发起无望业务准备。真实余额不足则保留拒绝；不可删除历史、挪动隐藏账目、减少业务证据或以 reuse=True 越过门。

## 限界验证

派生新私有 launcher/计费读者之前先完成静态额度清单，检查原 launcher 的前置 admission(False)、注入回调和业务前 admission(True) 三处均走同一阶段账本。以冻结 RED 数值复算旧拒绝；模拟临界+1B、两个未释放资源并存、managed OUT 增长、历史 scratch 新前缀、物理余量不足、停机/预算并发与 7 MiB 余量被吃尽，全部拒绝，再用无业务真实边界验证收盘/收费。原代码与 RED 只读。只有按原 resume 计划同锁完整重做三个门、两独立负控、全部审计及其余前置后才可能进入唯一两节点；本轮不建槽、不实施、不运行、不入队，05 和既有账本原样。

## 输入 SHA‑256

- `7b65019eb9b4f83aee06f902eed4d53cc1f40c6f67cff061e48b37a57b181e98`  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-handshake-attempt06-admission-red-01.json`
- `854114c975073ca877ad155a5a0ff80e3f16a7ea636da9583bfbd27775a35380`  `/tmp/bigsmall-standard10-bounded-driver-01/launch_standard07_handshake_attempt06.py`
- `4f19b5ea7c058f3871f4c0c12cdf7d15d8e590d451e701b448935ed2132a5491`  `/tmp/bigsmall-standard10-bounded-driver-01/launch_standard07_disk_retry.py`
- `17b976074753bda5ad3c68b24822fa651fe1e34318b22900cb182f2f5fb6ac2e`  `/tmp/bigsmall-standard10-bounded-driver-01/launch_standard08_scratch_segments.py`
- `3cfde46c14f5b669c5e1dff4b628f67f8a63d9fbed752684bb0ef7bff410cb32`  `/tmp/bigsmall-standard10-bounded-driver-01/launch_standard10_v2.py`
- `d8746bef44cd39c3559b4c1525213ae97b276999927e975b1acbe2b690326e6a`  `/tmp/bigsmall-standard10-bounded-driver-01/standard07_disk_scope.py`
- `d9b44133e4e7d3368b944e6f5f1d0b8b1c17edf01fc27a5d166aad5b0fc71e2b`  `/tmp/bigsmall-standard10-bounded-driver-01/launch_standard07_quiescent_retest_04.py`
- `9f10c196cf3f301a3d9f6a2dc9daf936bb9d087ab1458fafa91630d3daec6b7f`  `/tmp/bigsmall-standard10-bounded-driver-01/launch_standard07_quiescent_retest_05.py`
- `9464bb5f5d57e2792b392cf36c5777412b47dae904004944658b56ca957c8d4a`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-current-5192-standard07-terminal-handshake-attempt06-resume-20261204/plan.json`
- `e754db27c6a2f0219fba4cf101449c33c69283dd731eab0de79df7dd1c9e1a26`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-current-5192-standard07-terminal-handshake-attempt06-20261204/plan.json`
- `b28801e24ee2ebe446cbf5ee2295ef43c258f0d7dbfe01a7059df4bc3868fd36`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-current-5192-standard07-native-census-hotpaths-20261204/plan.json`
- `9919b0e2306d197117d9def213272e1df6dfe493a20daabfaf02f0688fbee81e`  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-native-tree-qualification-01/pressure-verified.json`
- `7dd56ae1cf367bd5def080b0c983398fa0fb711de0874908f67f315831d7d73b`  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-native-tree-qualification-02/pressure-verified.json`
