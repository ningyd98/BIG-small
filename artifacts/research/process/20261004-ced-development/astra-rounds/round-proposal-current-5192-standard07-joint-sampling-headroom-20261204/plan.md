# Standard-07 联合采样与解冻余量

GPT-6.2 Astra · 仅计划

1. 修正双管道后，3个进程fd2为父管道、两路EOF，stdout 373B、stderr 0B。五个已完成样本round-trip(ns)为 [17937927, 17014245, 66109692, 88664955, 75699843]，最大已完成gap 95815938 ns；第五样本覆盖271条目、4任务、含删除映射。第六轮只余1.869095ms给systemctl thaw，随后超时，outer -15；失败轮没有完成时刻，不能算作第六次通过，也不能从这条日志推出正常thaw只需1.869ms。20轮完整资格及6分支业务证据仍欠。

2. 先只在新无业务控制中以同一 CLOCK_MONOTONIC 时间轴记录上一轮完成、当前起点、freeze提交/确认、census各独占块、thaw提交/返回/frozen=0确认、最终完成和父调度/双流处理。把上一轮完成到本轮启动的可运行时间与本轮冻结时间分开；记录截止剩余、真实systemctl耗时及失败回收实况。每轮截止仍为原100ms绝对deadline。核实际 mount_id() 动态调用次数、fdinfo open/read/close占用；FD锚定遍历、已删除对象/对端fdinfo、proc map扫描分别计数，不双计嵌套。以无插桩/轻插桩AB/BA估计探针开销，初始低负载与退休高负载分列；无热区证据不预支收益。

3. 优先候选仅替换本机已固定活fd的mount_id实现：用经本机头文件和libc验证ABI的statx(fd, "", AT_EMPTY_PATH, STATX_MNT_ID, &buf)，检查成功与stx_mask含该位，读stx_mnt_id。用与fdinfo相同的普通mount ID，绝不切换到STATX_MNT_ID_UNIQUE或以st_dev代替。不改变路径open/O_PATH及身份/fstat核验；不把本进程fd用法推广到远端/TID数字fd，保留对端fdinfo flags/mnt_id及相应mount namespace解释。不得跨样本缓存fd号、挂载或对象。ENOSYS/EINVAL/不支持mask等仅在同一仍持有的fd上回退原fdinfo；EBADF、身份竞争、已观测不一致/不可证不放行。回退路径也须同一deadline达标，否则停。

4. 同一仍持有fd做双读只读等价：真实ext4、tmpfs、同dev不同mount的bind及嵌套bind、procfs目录fd及经/proc/PID/fd打开的真实目标、O_PATH文件/目录/已删pin；跨namespace用实际mountinfo对照且显式区分mount ID的视图。测试退化mask/系统错误/已关闭fd、根更换与嵌套挂载拒绝。确认ReferenceObserver继承的bound调用和直接导入的mount_id均有实际覆盖，不动安全策略。候选必须与原版的计数、57,344 B两对象基准、恢复/拒绝判据一致。静态可用不等于资格。

5. 第二个独立因素是20ms空档。先固定原空档对照statx或fdinfo，再在同负载以预先选定正值（例如10ms）单变量交错对照。变更只影响下一次开始时间，不移动任何已确定deadline、超时或恢复预算；不缩减freeze/thaw核验。记录累计冻结/解冻区间、业务可运行间隔、CPU ticks、屏障真实推进、本片1800s业务时限及产品时钟照常运行，不能以频繁冻结饿死worker换取好看的gap。若缩短空档与业务可运行性不兼容，保留20ms或阻塞。本轮不授权单独改变产品时钟。

6. 最终资格在独立新进程以真实原gateway、父双流、同ext4/SQLite+rename、240个基础文件、至少原退休期条目/任务/映射负载重演连续20轮；至少两次独立无细粒度probe运行，保留全部尝试与失败，包括第六轮旧失败。逐轮真实thaw完成与完成gap都≤100ms，给出每轮剩余deadline、最小thaw余量、最大值、总冻结时间和实际业务推进；另用延迟注入确认超时时立即由原独立watchdog在0.75s内回收并真实wait，不能以延迟thaw或忽略失败轮取得通过。复核原48MiB/64MiB止损、32GiB硬门、总30GiB与10GiB保底。若收益不足、发现新根因或时序证据缺失，记录后停止。仅联合资格达标且父轮其余控制全部签收，才可另行启动03；本次不改驱动、不运行控制或业务。

## 输入 SHA256

- 5fab8f84a0028623541ac4d13311afbcf2336aba4c76969e3617e02d7bc116a7  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-joint-monitor-control-02/failed.json`
- 7f2d7e5c12a279fd0bc8f63a75c64bd4f2419c71a15634eae414a084cdeef27e  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-joint-monitor-control-02/monitor.jsonl`
- ad9f4572b6abccef2fef5fd69b12586cfb629038fdc23864cc216a7f28df304b  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-joint-monitor-control-02/worker.stdout`
- e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-joint-monitor-control-02/worker.stderr`
- e94dda76eba0c477e9862f06f6d0269b30076d203d316d92e6609c2478b2ced1  `/tmp/bigsmall-standard10-bounded-driver-01/standard07_quiescent_monitor.py`
- 6bdccff47b2b0bdacd7d35549b30482c4cfbe152976841fbb935f04e00c09d46  `/tmp/bigsmall-standard10-bounded-driver-01/check_standard07_joint_monitor_v2.py`
- e6fc3a1956a2c569a7cab857884122302ed5042340ac81027368a01d7445082b  `/tmp/bigsmall-standard10-bounded-driver-01/standard07_quiescent_lifecycle_v2.py`
- 32b49eae6628be2af9bd81841fd5f91258c874fe76202270beb5fe0d2dfcdd6a  `/tmp/bigsmall-standard10-bounded-driver-01/standard07_scope_entry.py`
- a2f9669b9a74c46f1aa7717ab53c64d92103dac9c26decb70ef680797fb27d28  `/tmp/bigsmall-standard10-bounded-driver-01/standard07_scope_references_v3.py`
- 06e0d18da6613bcfb6f79608a44ad1b8e9d8ddc24bec7582688b39a6f001d59d  `/tmp/bigsmall-standard10-bounded-driver-01/standard07_disk_observer.py`
- a3c5d33873e3419e05ae9fca5091fcd0a106aac0b2a6dbf62b2f39d31e0c8ee4  `/tmp/bigsmall-standard10-bounded-driver-01/standard07_frozen_references.py`
- f2c682581e1652bac4d99913939895926a4f9e67d6420f3fd4d505079eb946ad  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-current-5192-standard07-joint-stderr-pipe-20261204/plan.json`
- 95e9d84ced12dec055e278ac4bcc5f6a983f4e684faed7da36472a1183e29511  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-current-5192-standard07-freeze-sampling-latency-20261204/plan.json`
