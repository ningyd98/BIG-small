# Standard‑07 第六次受限补测与终态握手

## 用途与既有事实

仅授权具备下列条件后的 06 独立业务槽；本轮只存计划。05 两个软件用例确实 PASS，73 条记录、62 实物、六分支、零步、父 0 双 EOF，但缺终态证明；现行同代账 5176 PASS /14 SKIP /2 FAIL。bare 交付库已解析提交 6aa858f554aa2a7f115592bd27ba604bd540bbf1。两份 v3 冷读 SHA 均为 6be6a71579cc405a9808252bc7465fb1a64b954d646fd7a45a681ceca71849a4。两个无业务正控均实际双零、3 个 pidfd 退出、HMAC 通过、双 EOF 父 0，最大 gap 26.934/25.931 ms。原提前释放与错 MAC 均拒绝。这些仅为进入本轮的资格来源。

## 固定入口与兼容性

新建互不覆盖的 development-06、qualification-06、空磁盘叶和 disk07-06-before/after Git 标签；复核三库、5b93a70d 产品、1b8818484b665c5153fb94b5d4c782d6b10b1b288c7a8eddea0fa86e19fcc6d0 源代、venv/外部工具及全部 pins。新私有 gate 只有正控模式和登记的唯一业务 argv；固定解释器、worker 路径/字节、原 label/root/parent net ns 参数及 selector 摘要，无任意命令。原 stdin=/dev/null、stdout/stderr 直通、close_fds、原 wait 与有序 wire ABI 不变。审查整个 worker→guard→inside→audit 链的 namespace PID/PPID、netns、PID 身份关联与实际源码进口。原 diagnostic 的 parent 是网络命名空间，guard 回执 pid 与 worker 审核须对应实际 guard；gate 子 PID 是原 wrapper 而非所有孙代 PID。先用同拓扑无业务身份见证和原正常预检确认父子关系、fd0、隔离/只读源及按正确身份 join；若有硬编码或无法验明，同时保留实际拒绝并回 Astra，不改原断言。

## 同一独占租约内的三项启动门

按原次序重做一次完整无插桩原生负载、真实 8 MiB 每件正控、真实 48 MiB 阈值停止负控。第一项连续20个满载完整样本各≥4进程/19任务/242逻辑FD/914 VMA，原 ≤100ms 与实际运行间隙；第二项在 06 相同 gate 和 monitor 上完成 READY、真实 wait、双冻结 challenge、真双零、完整 pidfd 退出与双流，另用本次 fresh nonce/密钥零业务负控验证错 MAC 和提前放行会拒绝；第三项真实累计到阈值，≤64 MiB、信号至空 ≤750 ms，保存实际设备、块、信号与 wait。不同测试用独立根/nonce，全部在同一 lease、observer/build 和同设备上完成，不重用旧回执。旧两套 20 轮资格仍须复核。真实 32 GiB 空间前置、累计 30 GiB 上限、10 GiB 保底与 256 MiB 波动、4 GiB cgroup 零 swap、原 CPU/PID/锁、1800 s 墙钟含冻结不变。

## 启动及采样握手

每个进程作用域使用独立 nonce/挑战及精确 unit 身份。gate 的原 READY 是唯一宿主控制前缀；worker 未启动时先固定 outer pidfd/tick/pgrp、真实 poll(7)、cgroup/mount/inode、events 锚和 scope 角色，启动独立 watchdog、确认首个真实 census 已完成才发送 !。从首次放行至终结以绝对时钟监护；每次确认冻结后才读成员、资源和 /witness，保留所有历史成员的 pidfd、tick、TID/namespace 与退出时标；成员不明、期限/容量越界立即停止。无需业务存活时满足资格夹具的人为满载数量，但所有实际成员均须完整监护。原 pytest 只跑一次原有序 conversion/source 两节点；严禁实机、出站及付费。

## 终态签收

原 worker 的真 wait=0；gate 是已核实的 subreaper，waitpid(-1,WNOHANG) 必须 ECHILD、单线程且已进入终态 seccomp。第一次冻结中从固定 gate root 的 /witness 有界 nofollow 读取 marker，核实际 argv 摘要、nonce、worker/gate PID/start 与时标、完整三角色；解冻后发独立挑战。第二次真冻结核同一 marker、挑战 HMAC、新鲜度、同一成员闭包，验证 outer 的已证 poll/restart、PID1 wait4、gate PID2 read(fd0) 与 seccomp。先证真实 thaw 再发独立 FINISH。以真 parent wait、两层双 EOF、无截断、原锚定 cgroup 确实 frozen=0 且 populated=0、全部历史固定 pidfd 实际退出为并列必要条件，明确区分曾见的三终态成员与业务期成员。识别阻止 fork/迁移盲区；缺证则保留失败。750 ms 收尾不延长墙钟，wire 中不混 marker/宿主诊断。假认证、组替换、早退或空读不得签收。

## 冷读与账本

新进程两次从 06 原始 wire、gate 两次冻结/挑战、watchdog、成员、双零、双流、Git 前后和资源原件重算。两唯一 nodeid 的 JUnit 与六条 setup/call/teardown 全 PASS；按原规范核 conversion、write、observer、audit、camera、clean 六分支及62件物证与真盘字节、零物理步。核完整73条的文件身份/顺序及本次独立摘要，禁止强求动态字段与05摘要一致。只在两份冷读一致且所有硬门成立后，与冻结 32 selectors/5192 个唯一节点做逐项差分，仅允许 Standard‑07 两个具名 FAIL→PASS，其余5190状况、14个跳过理由保持，结果应为 5178 PASS /14 SKIP /0 FAIL。明确软件覆盖并保留05与前序失败。任一新异常停此槽，保留 raw，另案处理；不自动补跑。

## 输入 SHA‑256

- `e886c8b7a730f9c0d1a6bfe4e30481b2696a119d1e624f43966f8540a9f5586f`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-current-5192-standard07-terminal-handshake-20261204/plan.json`
- `140bbdbc70525089f57d56882b874fa8c1800a4016baa634a694c50363b272e0`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-current-5192-standard07-terminal-bwrap-restart-20261204/plan.json`
- `f26d7cd57bc7d4b7b3c84e9e899dba947ef0d461e236b4c67998e787e6d0060f`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-current-5192-standard07-terminal-freeze-race-20261204/plan.json`
- `fa481eb808ec9fb16b0d839382a5afa8c4236f28975e7bc5dde7295a10db9b0c`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-current-5192-standard07-quiescent-retest-04-20261204/plan.json`
- `6be6a71579cc405a9808252bc7465fb1a64b954d646fd7a45a681ceca71849a4`  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-terminal-handshake-v3-cold-a.json`
- `6be6a71579cc405a9808252bc7465fb1a64b954d646fd7a45a681ceca71849a4`  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-terminal-handshake-v3-cold-b.json`
- `a7aff6a73c9849a6b02b05c5ccb844607b2b05816f2a9fee226d3b26649ad365`  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-terminal-handshake-v3-prompt-01/passed.json`
- `d63cc81a0101947c55222f976adca6184355671fb9a34b47f6902d6cd679c74a`  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-terminal-handshake-v3-delayed-01/passed.json`
- `1fe4dfe8ac011b0cb5a187cbca670fd7d95790ef46924624362b702413f7e807`  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-terminal-handshake-v2-premature-01/failed.json`
- `918fee87e40ebb5e6178a24d208c4d05f0832655fe83096589bdb5bf98d4003a`  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-terminal-handshake-v2-wrong-mac-01/failed.json`
- `9919b0e2306d197117d9def213272e1df6dfe493a20daabfaf02f0688fbee81e`  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-native-tree-qualification-01/pressure-verified.json`
- `7dd56ae1cf367bd5def080b0c983398fa0fb711de0874908f67f315831d7d73b`  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-native-tree-qualification-02/pressure-verified.json`
- `c1dbc6541184316255d0566aa0e9021bb1f43606061d090dae967348b539c803`  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-real-disk-retest-development-05/standard-07/wire.bin`
- `df5b2ce5cd96c9f785343294fa96c5c5dcdaa40db6b05fe04aa07555a39efdf3`  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-real-disk-retest-development-05/standard-07/outer-wait.json`
- `f2a56872614de1b07f3c19bdabdbafdf888bc87795fc155f4c1c209b2b3f88c5`  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/terminal-node-reconciliation-05/cold-a.json`
- `f2a56872614de1b07f3c19bdabdbafdf888bc87795fc155f4c1c209b2b3f88c5`  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/terminal-node-reconciliation-05/cold-b.json`
- `f244849c46b0215ba49272488b60dc9342e8fcd0fed9b64a66f71a399c276235`  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/frozen-collection-reference.json`
- `d6558a2fb731020d3b244d756c41a8469d4547f15823b5b88b6563fd4682dfcb`  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/whole-generation-collection-01/generation-identity.cold-a.json`
- `1952d863377fb1d32144639accac52d7224730ac63e1d6b4487662f889c1dc59`  `/tmp/bigsmall-standard10-bounded-driver-01/standard07_terminal_gate.py`
- `92b1624e863f5a6a65220d87cbf5f75aa1bd31a932ff5b5e809ff260e1d7e764`  `/tmp/bigsmall-standard10-bounded-driver-01/check_standard07_terminal_handshake_v3.py`
- `581727b7290436306f732d5089e21b84aee06bdf5fc43d7a54e7c90a1f26776e`  `/tmp/bigsmall-standard10-bounded-driver-01/read_standard07_terminal_handshake.py`
- `9f10c196cf3f301a3d9f6a2dc9daf936bb9d087ab1458fafa91630d3daec6b7f`  `/tmp/bigsmall-standard10-bounded-driver-01/launch_standard07_quiescent_retest_05.py`
- `03fd1e6178ae0ec8c372b2da255cefd498e95aabd43b13e2a747ff2689bf60ae`  `/tmp/bigsmall-standard10-bounded-driver-01/read_standard07_quiescent_retest_05.py`
- `812290946c5258981176afabf2282ae5096d4df5e685a0abad898f53e19f3693`  `/tmp/bigsmall-standard10-bounded-driver-01/read_campaign_after_standard07_05.py`
- `8d26fa9a9ff30c98106028b97e106a7cc9d0c0d2ad3a56a8092136ee21e8a941`  `/tmp/bigsmall-standard10-bounded-driver-01/run_standard07_disk_worker.py`
- `1f66f20c10866b8e528eadba180bc266c7b9398525b1f71bd275518bbe17efe8`  `/tmp/bigsmall-standard10-bounded-driver-01/run_standard07_diagnostic_worker.py`
- `963f24f57f1746e8da2fc1ff30af813126632d0735bcb6b3a551cfaaa64bd858`  `/tmp/bigsmall-standard10-bounded-driver-01/standard07_disk_guard.py`
- `82c488bb994296fbeed3f4a80b8ba9d3255d413bbc5eda84b639af50a37a7853`  `/tmp/bigsmall-standard10-bounded-driver-01/standard07_disk_wire.py`
- `d55e821b7f4c9a8a77fcd08f0fd9889afe3a67f9077c594902c4b3a124c21433`  `/tmp/bigsmall-standard10-bounded-driver-01/run_standard07_full_load_tree_check.py`
- `cf1b09070620bcf9d2a15b59269a0bd64ace65e67cbbaa80ba994b9bb8a75923`  `tests/test_native_observer_failures.py`
