# Standard-07 冻结树内只读目录 FD 验证

GPT-6.2 Astra · 仅计划

1. 20ms-02在4个已完成采样后报 unexpected scratch descriptor type；outer -15、双EOF，看门狗从已冻结状态按原路径回收三个已固定成员。此次没有具体FD日志。另一个真实同拓扑控制以writer独立fstat和frozen census证明已链接只读目录FD确实触发相同拒绝：/disk-stage/pytest/test_reset_conversion_failure_0/run，mode16893、nlink2、dev66309、ino29893264、flags八进制02700000、mnt1944。该控制只证明一种可复现原因。此前20ms/10ms各一次成功为独立样本，不能替代后继重复。

2. 仅新私有scanner的scratch分支增加最小目录判据与只读诊断，原普通文件/已删除文件和同盘非scratch路径规则逐字保留。当且仅当 S_ISDIR、st_nlink>0、无deleted标记、fdinfo.flags含O_DIRECTORY且access mode只读、无写入/创建/追加/O_TMPFILE等语义，目录路径严格在原获准case子树，才暂列待核。不要把O_DIRECTORY单独误判成复合位O_TMPFILE；未知标志或未证明的O_PATH变体拒绝。本轮不为根目录或未登记外部目录另开例外。

3. 同一frozen epoch先读取真实TID/fdinfo与FD目标，保存PID/TID/start_tick、fd号、flags、task mount namespace、bind mnt_id、mode、dev、ino、nlink和相对路径；在冻结期间通过已核实的inner bind根fd逐分量O_DIRECTORY|O_NOFOLLOW重新打开目标，要求该fd的真实mount ID与当前namespace scratch绑定匹配、fstat同dev/inode且身份稳定。独立host锚定的本轮完整目录遍历也必须在相同relative path找到同一dev/inode及合法父链；不得比较不同namespace的数值mount ID，不可复用上一轮directories。原扫描先做fds再walk时，显式延迟最终判定至本轮walk完整建表后、thaw前；缺目录或任何不一致立即拒。目录条目、分配块仅由树遍历计一次，多fd/跨线程另计引用数但不增加retired文件计量。检查并保留scope内可能通过目录FD进行openat写入的原路径/容量约束，目录FD本身只读不等于后代文件只读。

4. 先用原RED脚本真实重放，旧scanner应按预期拒绝；新候选应在同ext4/bwrap获得完全匹配的writer与observer证据，重复开启相同目录的FD总空间仍与独立fstat树账相同。负控包括已rmdir但fd仍开、硬换路径并保留旧目录fd、同dev异bind和嵌套mount、陌生目录/符号链接路径/越界、错dev或inode、伪只读标志、FIFO/设备或其他特殊对象、fd重用与scope成员丢失；原regular+WAL/mapping-only、真实多链接拒绝及48/64MiB阈值均须继续成立。每次拒绝输出有界条件/身份，无足够权限或稳定身份直接停止。

5. 保持原statx等价规则、独立watchdog、真实100ms绝对deadline及完成gap、原双管道、业务可运行间隙。按同一预登记空档和同负载在新根至少两次独立完整真实20轮，逐轮覆盖原要求的文件/线程、删除映射和thread-only WAL、实际目录fd与退链inode精确账；记录最大值和全体失败/回收时间，两个不同空档各一次不得合并充当同条件重复。双冷读相符且所有父门通过才算无业务联合资格。现时不运行控制、不改产品，两个原测试和六分支尚待真实执行。

## 输入 SHA256

- 81f839380126334ddfa7d710f00724332f92ed04f3f6d46b8cb748d0136dddda  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-directory-fd-red-01.json`
- ba7deca99d3d1fc9727cca0c0dfc79575bb5bb6e75a3e7018e80bec3f916dd47  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-joint-statx-20ms-02/failed.json`
- ab13b1344b57420aea212ed78650c43b3c12a3902f0d2a95c19af6e4c8f1cfe7  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-joint-statx-20ms-02/monitor.jsonl`
- 88fe142e551b36b81331977021a04f18f9a04082746184902eb2c325f1a50503  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-joint-statx-20ms-01/summary.json`
- 8472ee4852a1b203c07fb71da009c6ce68e30fb0434e111669ce2c402f8b1048  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-joint-statx-10ms-01/summary.json`
- a2f9669b9a74c46f1aa7717ab53c64d92103dac9c26decb70ef680797fb27d28  `/tmp/bigsmall-standard10-bounded-driver-01/standard07_scope_references_v3.py`
- 9d132b8cc7ebfb51f69fdc0985b80cf8362d541cdaa3dee95ce41f38cffb5f65  `/tmp/bigsmall-standard10-bounded-driver-01/probe_standard07_directory_fd.py`
- a3c5d33873e3419e05ae9fca5091fcd0a106aac0b2a6dbf62b2f39d31e0c8ee4  `/tmp/bigsmall-standard10-bounded-driver-01/standard07_frozen_references.py`
- 06e0d18da6613bcfb6f79608a44ad1b8e9d8ddc24bec7582688b39a6f001d59d  `/tmp/bigsmall-standard10-bounded-driver-01/standard07_disk_observer.py`
- e94dda76eba0c477e9862f06f6d0269b30076d203d316d92e6609c2478b2ced1  `/tmp/bigsmall-standard10-bounded-driver-01/standard07_quiescent_monitor.py`
- a990a8cf8eafa11ac096101d09a3ea1e45dc4b981e3e8bb7c7b1aec7316cea8b  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-current-5192-standard07-joint-sampling-headroom-20261204/plan.json`
