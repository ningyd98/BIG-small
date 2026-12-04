# Standard‑07 原生压力下的扫描热点

## 实测与因果

失败轮独占时间分别为 scratch_tree_accounting 48.599 ms、VMA 读取与分类 34.569 ms、另计对象打开核验 4.237 ms、19 次线程 FD 遍历及 fdinfo 18.212 ms、freeze request 3.993 ms、挂载表解析 0.448 ms。挂载表解析优先级低。绝对期限 1104042251423756 ns，终止开始 1104042251906447 ns，父层报告进程变化 1104042284756988 ns，双流 EOF。scratch 树扫描窗口跨过期限；48.599 ms 含终止期间的时间，只能作为调查上限。应同时报告未受终止干扰的完整样本及期限前部分。

## 第一候选：VMA 解析

在私有派生 scanner 的 maps() 将行一次拆成最多六列，直接传给等义解析器，避免同一行再次 split。保留其他设备行原有的先后判断及无路径形式，同设备各行仍逐个检查设备、inode、权限、范围、offset、路径和已删状态。只在单次冻结、已核实的同进程根及挂载视图内复用纯词法转换，例如原设备字符串到数字或路径分量；限定缓存大小，退出即丢弃。继续使用原 root FD、对象打开、身份与真实只读 mount 核验及最终复核。不可将权限判定、可写性或异常结果纳入词法缓存。原有分支及身份缓存边界逐项比对。

## 第二候选：树扫描

先对成功完整轮及超时前区间分离目录枚举、O_NOFOLLOW 打开、fstat/mount 验证、退休对象复核、分配量求和和证据序列化。仅当定位出重复 CPU 工作才单独派生去重的纯计算版本，如对同一笔已验证 stat 仅构建一次记录；每个目录/叶仍持有原 fd 锚、复核同一挂载及前后身份。保留块计数、删除但仍有 FD 或映射的对象、目录单计和不确定即拒绝。若热点是不可省的真实 I/O，维持基线。

## 第三候选：线程 FD 表

须取得同业务 bwrap、同权限和 namespace 下 KCMP_FILES 的真实大小两组对照，共享线程返回 0，主动分离文件表的线程返回非零且独有 WAL 可见。主机线程已有返回 0 仅作线索。仅在冻结内以固定 TID/start_tick/namespaces 对各线程与代表逐个比较，前后都证明共享才可按表扫描一次；逐线程保留原逻辑证据、FD 数及权限核对，分别输出逻辑 FD 引用数、唯一表项数与节省的遍历。分离表逐项扫描。EPERM、不支持或无法证明共享时回到完整逐线程扫描；成员或身份变化照原规则停止。

## 对照与运行条件

先核输入 SHA、原独占 lease、三库只读来源、磁盘/内存准入及同一隔离配方。每个候选单独改动，在固定无业务 barrier 读同一冻结快照，比较有序每 VMA/TID/FD 判定、首次错误、mount/dev/inode、块与退休清单；先做离线差分再做真实对象对照。覆盖无路径/带空格、同名异 inode、读写混合、同设备异挂载、隐藏与已删映射、symlink 与嵌套 mount、分离线程 WAL、目录 FD 及拒绝路径。用原始/候选 AB、BA 次序在独立等负载进程计时；双读本身不得延长任何一次冻结，超时即记失败，差分双跑可用独立屏障快照。带探针值只定位，资格采用未包装主路径。未证明等价或未改善的候选不叠加。

## 准入与归档

候选需两组各 20 次连续满载完整样本，每次实有 ≥4 进程、≥19 任务、≥242 逻辑 FD、≥914 个 VMA，保留原生库、同设备映射、真实树与压力屏障，逐次登记实际唯一文件表和表项。逐轮保持原 100 ms 完成间隔与期限、0.75 s 回收门及真实运行机会，保留迟到、失败、独立 watchdog、父异常、信号、wait 与双 EOF。两冷读核对 raw SHA、先后时标与全部阈值。新输出目录，不覆盖首轮。此轮仅规划无业务资格；attempt‑04 不启动。

## 输入 SHA‑256

- `f2df76b12688f97d8618a578d9738922f0e3c52b37baafcad9543d30ab741c72`  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-anchored-native-pressure-profile-01/exclusive-profile.json`
- `26f01c37239e9db57a3f574576329e2e74b9814228745d98b369cff213c17ad1`  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-anchored-native-pressure-profile-01/failed.json`
- `711c39477016b3703dd711a5776d438f2234c5dbf5411d1974d7d3fcf6efe29d`  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-anchored-native-pressure-profile-01/monitor.jsonl`
- `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-anchored-native-pressure-profile-01/worker.stderr`
- `a22a1cddb02f27314ab1de8149a6de1bc5dbda55f5a3ab59dfc63b902df4ba3b`  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-anchored-native-pressure-profile-01/worker.stdout`
- `6f6d63462ae0e35a821a6401264c41ed2bb9d6e09dba61de4a7f6ee497c828a6`  `/tmp/bigsmall-standard10-bounded-driver-01/standard07_scope_references_v5.py`
- `cef811f6304dbcdf0cc9abd87360f7cfb1e01902ed8a675f630a74887a20af63`  `/tmp/bigsmall-standard10-bounded-driver-01/standard07_scope_references_v4.py`
- `c74e68c0727a3bdbcbef278fb45e46844530e2c00a1454b17086d970006b0306`  `/tmp/bigsmall-standard10-bounded-driver-01/standard07_mapping_identity.py`
- `ee96d8b5059447c8010cfa3040557e3ca21e1db4da19df889596131cfa10c416`  `/tmp/bigsmall-standard10-bounded-driver-01/profile_standard07_native_pressure.py`
- `72a11c3a2b919d9b77f3683c4b24855b708b68ca4d0b5f9b1909fefbfcf84d51`  `/tmp/bigsmall-standard10-bounded-driver-01/profile_standard07_scope_accounting.py`
- `a8ec932c1c554ff4ac7aea139e1221e5d40098a005d27ce258d1ef0070f7c09e`  `/tmp/bigsmall-standard10-bounded-driver-01/check_standard07_mapping_pressure.py`
- `542b470e7fac249b9bc1e890a6b19bd8ffbfb359ad0332aa4e7647e4706c2b71`  `/tmp/bigsmall-standard10-bounded-driver-01/run_standard07_mapping_pressure.py`
- `598ac692e282443b21bd86f727eab7157d05b263c63b0af683c80bc7dc67f890`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-current-5192-standard07-native-pressure-deadline-20261204/plan.json`
