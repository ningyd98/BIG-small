# Standard‑07 原生压力下的监护期限

## 本次证据与边界

无业务压力对照完成 15 轮，4 进程、19 任务，最多 1212 条 VMA（1028 条同设备）；已完成样本最多 76 FD，最后一次 60 FD，242 FD 屏障到达后没有完成相应取样。第 16 轮在末段 verify_directories 的 proc fd stat 收到 ENOENT。独立看门狗报告 monitor_deadline，在绝对期限后 0.187627 ms 开始发信，17.309510 ms 后确认四个 pidfd 成员退出；outer −15，双流 EOF。本次存在先行的真实到期处置；失败位置只表明父观察器当时执行到哪里，不能据此定位耗时最大部分。03 在最后成功后 123.125725 ms 记录错误，上一完成间隔 96.054 ms，thaw 余量 7.947 ms；该次没有独立 watchdog 终态，原因保留未知。低负载 v5 的 25 样本最大间隔 80.470 ms 只作为对照。

## 诊断前置与采样

复核全部 pins、独占 lease、真实 ext4 余量与累计预算、同隔离网络和 cgroup、原载荷/控制参数。预注册一个新私有无业务输出根，保留原件。使用同一 CLOCK_MONOTONIC 纳秒时基，记录绝对期限、上一完成点、间歇、freeze 请求/确认、成员及线程枚举、每进程 root/ns 与 mountinfo 读取/解析、fd/fdinfo、maps 遍历及文件身份解析、scratch 锚定遍历/块计数、最后目录与成员复核、thaw 请求/确认、收流及落盘。按阶段记录调用数、条目数、首尾、独占时间及未覆盖余量；嵌套区间仅计一次。用预分配定长缓冲，保留最新未完阶段及开始时刻，另测包装本身的开销。运行到期仍立即止损，不为收时标延迟处置。

## 故障排序与证据

独立看门狗向宿主私有有界通道发布 sample_id、unit/cgroup 与 pidfd 身份、deadline、冻结状态、信号开始/返回、解冻、回收与退出。父层分开记录原异常和发生时刻、最后完整样本、实际 wait、两流限长及 EOF；冷读依单调时钟关联。证实信号先行且 scope 相符时标记 deadline 主因并保留 ENOENT；若先有身份故障，或证据缺失/时间重叠不能定序，分别记录而保持不确定。控制包含正常、故意拖过期限、期限前身份错误、看门狗回执丢失。原 0.75 s 回收上限单独验收。

## 证据驱动修订

先报告同载荷每阶段实测及最慢样本，再挑一个有足够时延贡献的私有观察器改动做配对。可先复用同次冻结期间逐进程实际读回、字节相同的 mountinfo 解析结果；每进程前后仍核 pidfd/start_tick、锚定 root 的设备/inode/mount 与命名空间、原始表及成员，防叠挂歧义。若拟合并读取本身须独立证明冻结内共享相同 root 和命名空间视图、排除外部挂载变动并保证末端逐进程复核，否则只共享解析。各进程不同根、同名不同 inode、不同 namespace、bind 叠挂与表变化均作负控。每线程 FD 完整枚举为默认；共用表仅可在本机确证每对 KCMP_FILES 同表并保留成员/身份前后核验时另评估；EPERM、不等或不可证维持逐线程。保留已删、映射专有和 scratch 的全部身份及分配核验，禁止跨样本缓存。

## 资格与止步

冻结旧/新实现及负载指纹；两组独立各 20 个连续完整满载样本，每个满足 ≥4 进程、≥19 任务、≥242 FD、≥914 VMA；保留原实际多库映射、真实线程私有 FD/WAL、mapping-only 与目录项压力。按原完整间隔和冻结周期 100 ms 门逐样本判断，记录最坏值、可运行间隙及所有慢样本；原回收 ≤0.75 s、权限/资源阈值与故障拒绝均须通过。到期、覆盖不足、身份漂移或缺证即保留失败。仅计开发控制资格；两个原用例仍待独立签收，本轮不启动 attempt-04。

## 输入 SHA‑256

- `800714755db97235d289771b3a43018df8a943be285d01356561ec011ddeb614`  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-anchored-native-pressure-01/failed.json`
- `07ce9deb0ad212f3620135ed4972e4fab1e74b3b2d04bf46b04515fb5ca8be27`  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-anchored-native-pressure-01/monitor.jsonl`
- `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-anchored-native-pressure-01/worker.stderr`
- `43595d9a7be8377b691de0b77ca4f15ed1e73cde94b986ab1e9108c40057d950`  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-anchored-native-pressure-01/worker.stdout`
- `6f6d63462ae0e35a821a6401264c41ed2bb9d6e09dba61de4a7f6ee497c828a6`  `/tmp/bigsmall-standard10-bounded-driver-01/standard07_scope_references_v5.py`
- `cef811f6304dbcdf0cc9abd87360f7cfb1e01902ed8a675f630a74887a20af63`  `/tmp/bigsmall-standard10-bounded-driver-01/standard07_scope_references_v4.py`
- `c74e68c0727a3bdbcbef278fb45e46844530e2c00a1454b17086d970006b0306`  `/tmp/bigsmall-standard10-bounded-driver-01/standard07_mapping_identity.py`
- `a8ec932c1c554ff4ac7aea139e1221e5d40098a005d27ce258d1ef0070f7c09e`  `/tmp/bigsmall-standard10-bounded-driver-01/check_standard07_mapping_pressure.py`
- `542b470e7fac249b9bc1e890a6b19bd8ffbfb359ad0332aa4e7647e4706c2b71`  `/tmp/bigsmall-standard10-bounded-driver-01/run_standard07_mapping_pressure.py`
- `e94dda76eba0c477e9862f06f6d0269b30076d203d316d92e6609c2478b2ced1`  `/tmp/bigsmall-standard10-bounded-driver-01/standard07_quiescent_monitor.py`
- `f48c1b35d29fcb3549d05bf7e46c6c4d01b8cdc9f808a6caa63ad90317a2e9a2`  `/tmp/bigsmall-standard10-bounded-driver-01/standard07_quiescent_lifecycle_v3.py`
- `8f4cae3f0221e66007d4eefd6232e60573c368836c1cacec6df098f7c5dfb44a`  `/tmp/bigsmall-standard10-bounded-driver-01/check_standard07_joint_monitor_v3.py`
- `3e930b94ffff292aa96dea7356ffcbfa39478d6ffd1505c3c1bccf78c59698ce`  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-real-disk-retest-development-03/standard-07/disk-watch.jsonl`
- `7d688e7d8d0fd05783fa42501bb91090fe1f6dc7f3067f2a001d3b7ed7218fe7`  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-real-disk-retest-development-03/standard-07/outer-wait.json`
- `bacbe3e59b7b3f64f12f55089db01a7030e64577fd40e18dd88d177a20ca03c4`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-current-5192-standard07-readonly-mapped-source-20261204/plan.json`
