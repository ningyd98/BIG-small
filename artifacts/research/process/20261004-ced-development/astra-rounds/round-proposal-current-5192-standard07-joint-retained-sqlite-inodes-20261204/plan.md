# 联合控制退链 SQLite inode 精确归账

GPT-6.2 Astra · 仅计划

1. 固定真实时序与原始stdout中独立writer的WAL/映射身份。该退休样本4个inode，94208分配字节；目标WAL 48块、仅映射文件64块共57344 B；先前合法固定的SQLite journal 8块和shm 64块共36864 B。SQLite路径可重新出现，按dev/inode/mount区分。控制只把总量等于两目标作为通过条件，因此会误拒真实保留量。最后failed.json主要记清理异常；不把它引用为原业务断言的原始错误文本。

2. 仅给冻结扫描结果增加有界的逐inode账目，并修正私有联合控制及其冷读。每个仍持有的已退链普通文件在冻结内直接fstat，记录采样时刻、scope、mount ID、dev、ino、已证父身份、最初允许路径、nlink、size、st_blocks及live引用证据。按(mount,dev,ino)唯一汇总，fd与映射同时持有只计一次，累积pin与本轮新退休列表分开。保留原对未证明对象的拒绝，无真实pin不入已验账。

3. 逐采样与writer侧barrier真值按身份关联两个独立目标，校验thread-only WAL与无数据fd的mapping-only实际证据。所有其他退休对象须逐个证明此前合法捕获、同挂载/父目录、实际fstat及持续持有；不强制每次都出现同样数目的临时文件。核 retired_count 等于唯一账项数、retired_blocks_bytes 严格等于所有st_blocks×512之和，并分别复核整树logical和allocated原始账。绝不改成>=57344，不以路径猜归属或减少计算。

4. 无业务负控覆盖遗漏任一必需身份、同名错inode、重复fd/映射计费、漏掉真实额外pin、伪造额外块抵消丢失对象、无身份账目及额外pin持续写增长。正控至少一次真实触发目标与额外journal/shm同时保留，重算恰等式；只有两目标的合法样本同样必须通过。每轮证据有界，不能以截断清单恢复成功。比较增强记录开销，联合20轮仍须完整、100ms绝对deadline与完成gap均达标，磁盘阈值和采样规则原样。另案治理清理错误；本轮仅资格不改变两项业务覆盖。

## 输入 SHA256

- cd9e042e4c97b8f2bef8c9b88246ccfc14fda2c72ce9a7db1d23283bf19ff41f  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-joint-timing-fdinfo-profile-01/failed.json`
- fac5d4d3ff63267a8859470cdbeab1e242878c767056b4c1f8a38310686cba22  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-joint-timing-fdinfo-profile-01/monitor.jsonl`
- 7413925873f5a67c13b4ee7303eb5bfdafa53d3a4e51e7ab8b7f0a3b44e3464f  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-joint-timing-fdinfo-profile-01/lifecycle-timing.json`
- ca773cf921213b09d604e29423c7b7b680243540a6cc376bbfda019bf16cba6d  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-joint-timing-fdinfo-profile-01/worker.stdout`
- 1cc5ebe9b991899e0cac1ad4c9d37e6222dac4a9f07a7220eb0ed65fc10e7cc3  `/tmp/bigsmall-standard10-bounded-driver-01/profile_standard07_joint_monitor.py`
- 6bdccff47b2b0bdacd7d35549b30482c4cfbe152976841fbb935f04e00c09d46  `/tmp/bigsmall-standard10-bounded-driver-01/check_standard07_joint_monitor_v2.py`
- e94dda76eba0c477e9862f06f6d0269b30076d203d316d92e6609c2478b2ced1  `/tmp/bigsmall-standard10-bounded-driver-01/standard07_quiescent_monitor.py`
- 06e0d18da6613bcfb6f79608a44ad1b8e9d8ddc24bec7582688b39a6f001d59d  `/tmp/bigsmall-standard10-bounded-driver-01/standard07_disk_observer.py`
- a3c5d33873e3419e05ae9fca5091fcd0a106aac0b2a6dbf62b2f39d31e0c8ee4  `/tmp/bigsmall-standard10-bounded-driver-01/standard07_frozen_references.py`
- a2f9669b9a74c46f1aa7717ab53c64d92103dac9c26decb70ef680797fb27d28  `/tmp/bigsmall-standard10-bounded-driver-01/standard07_scope_references_v3.py`
- a990a8cf8eafa11ac096101d09a3ea1e45dc4b981e3e8bb7c7b1aec7316cea8b  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-current-5192-standard07-joint-sampling-headroom-20261204/plan.json`
