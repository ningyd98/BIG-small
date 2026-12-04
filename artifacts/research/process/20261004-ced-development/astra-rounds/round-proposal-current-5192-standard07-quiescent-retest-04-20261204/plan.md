# Standard‑07 第四次受限补测

## 签收依据

两个独立未经计时包装的原生压力对照，各有 20 个合格满载样本，最低 4 进程、20 任务、285 逻辑 FD、1220 VMA、1029 同设备 VMA。最大 gap 74.353015/80.401199 ms。各自 pressure-verified 中的 raw_timing_sha256 必须重算，分别为 78a9f8afc6532bb95d63d3be00791a9ac8b2b12668b2eb262a7f345c655e3bcc、080008eb29d596a4d6ff48afda047031c70aa569f3d3d6e41127c46802c76743。170 路径、真实 ext4 detached/map-only 及 241 文件词法对照支持候选；14.309→0.276 ms 仅为重复路径检查。03 的 62 个完整样本、−15、空 wire 和未知 VMA 身份永久保留；独立看门狗对照能证明不同现场的先行到期，不能追认 03 原因。

## 启动前

先在两个独立进程冷读资格、输入 pins 和冻结新代 1b8818484b665c5153fb94b5d4c782d6b10b1b288c7a8eddea0fa86e19fcc6d0。签收候选 launcher、worker、reader、固定顺序 wire 以及监护实际 import 路径/SHA；业务与控制必须使用同一树检查、VMA 锚定、线程表判定、独立 watchdog 和双流终结模块。仅新建 standard07-real-disk-retest-development-04 与独占空 ext4 叶。持有同一业务 lease 至结束；用真正三库只读 overlay 核 HEAD/index/status，标签 disk07-04-before 与 disk07-04-after。原 preflight 及锁序通过后才可发起业务。

## 资源及同锁控制

按当时分配量、历史保留与最坏在途计费，30 GiB 总上限、至少 10 GiB 物理余量及 256 MiB 波动不变。真实 basetemp 同设备私有 bind，statvfs 留足 32 GiB 加受控写量，产品原 guard 必须实测通过。4 GiB cgroup、零 swap、原 CPU/PID 限额与隔离。复跑一次原不插桩原生压力资格，连续 20 次各 ≥4/19/242/914，逐轮完整间隔与周期 ≤100 ms、实际可运行间隙可见，原生 wait 0 双 EOF。同 ext4 两项真盘控制：验证每件 8 MiB 硬限与超限拒绝；达到 48 MiB 实际分配触发停止，≤64 MiB 上限，信号到成员全退出 ≤750 ms。核实块数、pidfd、信号/父 wait 与余量。任一不符停止。

## 唯一实际试次

按原序在一次原 pytest 进程执行 tests/test_native_observer_failures.py 下 test_reset_conversion_failure_vetoes_first_step_and_keeps_original、test_reset_source_failure_vetoes_first_step_and_keeps_partial。冻结原 selector、插件、原两节点执行入口、只读源与原 fixture，仅 basetemp 受控映射。1800 秒墙钟包含全部冻结；记录累计冻结与可运行间隙，不减时。核实每次完整 scope/根视图/线程表/树及已删映射，未知或权限异常立即止损。保存绝对 deadline、watchdog 的信号和全成员解冻/回收、父异常单调时标、原双流各自字节/EOF、真实父 wait。失败按上限并行排空 stdout/stderr，记录截断或缺 EOF；空 wire、部分流或不完整 JUnit 均保全。无自动重试、无硬件或云调用。

## 改账门槛

worker 退出前按原白名单导出两个节点的六组真实原件：conversion、write、observer、audit、camera、clean。逐组核 prereg、reset 与 recorder 确实运行，按原分支比对 capture/错误、clean 或 veto、partial originals 摘要与零物理步。不能由宽 raises 或单个错误字符串代替真实路径。要求完整固定顺序 wire、双流、自然 inner/outer 0、两个唯一 nodeid 的 JUnit 及有序六条通过 phase、前后 Git 与容量收据。两次独立冷读逐项重算原件与 SHA 后才可更新同代唯一节点状态，连到原 181 条结果并保留两次原失败节点和歷次中止记录。资格本身贡献零业务节点。新问题另轮处理。本轮只写计划。

## 输入 SHA‑256

- `78a9f8afc6532bb95d63d3be00791a9ac8b2b12668b2eb262a7f345c655e3bcc`  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-native-tree-qualification-01/monitor.jsonl`
- `9919b0e2306d197117d9def213272e1df6dfe493a20daabfaf02f0688fbee81e`  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-native-tree-qualification-01/pressure-verified.json`
- `843f4333623e1f7079a847ee090a56a2f3d57bfd8b06ff265777ab7edfdc7ca2`  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-native-tree-qualification-01/summary.json`
- `2bbe307fd32d7d5235f267a88566fba2514482bd8bad6cdea8ee0489742df3f1`  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-native-tree-qualification-01/worker.stdout`
- `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-native-tree-qualification-01/worker.stderr`
- `080008eb29d596a4d6ff48afda047031c70aa569f3d3d6e41127c46802c76743`  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-native-tree-qualification-02/monitor.jsonl`
- `7dd56ae1cf367bd5def080b0c983398fa0fb711de0874908f67f315831d7d73b`  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-native-tree-qualification-02/pressure-verified.json`
- `4a446f0747d289aac16559bbc8829b42a2e5211b02aed493aeb0acac218d8519`  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-native-tree-qualification-02/summary.json`
- `5d6070172d71724156f587179531687273cd571a64dbab0c51d70ae9ee780335`  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-native-tree-qualification-02/worker.stdout`
- `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-native-tree-qualification-02/worker.stderr`
- `7d688e7d8d0fd05783fa42501bb91090fe1f6dc7f3067f2a001d3b7ed7218fe7`  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-real-disk-retest-development-03/standard-07/outer-wait.json`
- `3e930b94ffff292aa96dea7356ffcbfa39478d6ffd1505c3c1bccf78c59698ce`  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-real-disk-retest-development-03/standard-07/disk-watch.jsonl`
- `883459f0d504d68b1b2dab02eec3b8ff94b62b6f856f1673012ae33f93a48d9f`  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-real-disk-retest-development-03/standard-07/supervisor.stderr`
- `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-real-disk-retest-development-03/control/supervisor.stderr`
- `52af861d8f947ace45c5109950b7da7950f492c86b75398e56a2b30e4a9616a1`  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-real-disk-retest-development-03/preflight/supervisor.stderr`
- `a302a1f5d981a084387b355aa89f48f850c38640317b657f5e52361a3af31c9a`  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-real-disk-retest-development-03/threshold-control/threshold.json`
- `734c6ee5b80660b085223b28b13b582e1f4b50869f46cd9eae82f95aef1859e6`  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-anchored-mapping-control-01.json`
- `2b57c2f93de590a90fa8a97d7cf2226e86a33a167ceb84cd43efa306d9733ecf`  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-kcmp-fd-table-control-01.json`
- `26f01c37239e9db57a3f574576329e2e74b9814228745d98b369cff213c17ad1`  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-anchored-native-pressure-profile-01/failed.json`
- `d6558a2fb731020d3b244d756c41a8469d4547f15823b5b88b6563fd4682dfcb`  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/whole-generation-collection-01/generation-identity.cold-a.json`
- `2300c87a53785c5c84f2284e6746c1c85d0ea854ba014c655af9ccfdd6d0ab6c`  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard-batch-development-01/standard-07/terminal-verified.json`
- `cf1b09070620bcf9d2a15b59269a0bd64ace65e67cbbaa80ba994b9bb8a75923`  `tests/test_native_observer_failures.py`
- `b670996d36826e3ad303459dd55b89f67f6c6f52a4b4e67392eacde2ee916d0e`  `src/cloud_edge_robot_arm/research/native_collection_application.py`
- `fe0b6c417eefce9fcec46392489369d8e9b07e23a29ae9f905aed1d16549a120`  `configs/research/native_operational_calibration.yaml`
- `d55e821b7f4c9a8a77fcd08f0fd9889afe3a67f9077c594902c4b3a124c21433`  `/tmp/bigsmall-standard10-bounded-driver-01/run_standard07_full_load_tree_check.py`
- `43484bc18a1ea5e82476c5eb6f9e68bc04786b69ea12b076310eade34056a3bb`  `/tmp/bigsmall-standard10-bounded-driver-01/run_standard07_full_load_controls.py`
- `df7a3c04068c71769c9b705cc6266c330920f2ba087ae919734cd5a2d49c7f83`  `/tmp/bigsmall-standard10-bounded-driver-01/standard07_tree_path_check.py`
- `c706031b343a15a72c64b0285e38af35f1ab79b2202633a6a0219820534ae919`  `/tmp/bigsmall-standard10-bounded-driver-01/check_standard07_tree_path_check.py`
- `e15a1f27c2e84ff70c2a9635d0ab7606785d2ef721706ef484586c076522d8da`  `/tmp/bigsmall-standard10-bounded-driver-01/standard07_scope_references_v6.py`
- `c74e68c0727a3bdbcbef278fb45e46844530e2c00a1454b17086d970006b0306`  `/tmp/bigsmall-standard10-bounded-driver-01/standard07_mapping_identity.py`
- `e94dda76eba0c477e9862f06f6d0269b30076d203d316d92e6609c2478b2ced1`  `/tmp/bigsmall-standard10-bounded-driver-01/standard07_quiescent_monitor.py`
- `f48c1b35d29fcb3549d05bf7e46c6c4d01b8cdc9f808a6caa63ad90317a2e9a2`  `/tmp/bigsmall-standard10-bounded-driver-01/standard07_quiescent_lifecycle_v3.py`
- `a62bf6aa90d7694acf11f51a7fd88ddfc5d3240ecca2bfa749fe9ea40f4fd37c`  `/tmp/bigsmall-standard10-bounded-driver-01/standard07_terminal_streams.py`
- `a70c87200cf965b06570a99a134f31053ef1393da4e187b401f7d723680e8329`  `/tmp/bigsmall-standard10-bounded-driver-01/check_standard07_terminal_streams.py`
- `01e45f0627cb617355961b5d27b37ca6002779ba59a8154788d57bef90608f06`  `/tmp/bigsmall-standard10-bounded-driver-01/launch_standard07_quiescent_retest.py`
- `8d26fa9a9ff30c98106028b97e106a7cc9d0c0d2ad3a56a8092136ee21e8a941`  `/tmp/bigsmall-standard10-bounded-driver-01/run_standard07_disk_worker.py`
- `82c488bb994296fbeed3f4a80b8ba9d3255d413bbc5eda84b639af50a37a7853`  `/tmp/bigsmall-standard10-bounded-driver-01/standard07_disk_wire.py`
- `628b5351c83b139f2d12324069a3e213ed7cb71b2f322c128bc6bd9d3dd8961b`  `/tmp/bigsmall-standard10-bounded-driver-01/read_standard07_quiescent_retest.py`
- `dad8b0bb3fa22797efc3d061971642799dc20162b914d357ef6b00a7485178c5`  `/tmp/bigsmall-standard10-bounded-driver-01/verify_suffix_git_namespace.py`
- `b28801e24ee2ebe446cbf5ee2295ef43c258f0d7dbfe01a7059df4bc3868fd36`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-current-5192-standard07-native-census-hotpaths-20261204/plan.json`
