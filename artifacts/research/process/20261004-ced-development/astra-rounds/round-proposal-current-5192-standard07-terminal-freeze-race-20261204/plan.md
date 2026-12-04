# Standard‑07 第五次实跑的测试与监护终态

## 事实与判决

05 已实际运行两个原节点，内外退出 0。来源报告经独立 receive 解出 73 条，JUnit 两项 PASS、phase 六行通过；六个 reset 分支及 62 项真盘原件逐字相合。wire 2143770 B，SHA c1dbc6541184316255d0566aa0e9021bb1f43606061d090dae967348b539c803；JUnit SHA b9d7b5f3a306dabd716324d410a5588b7b322a4108141006c0e6aacae90f2dd6，phase SHA ac9648d7df645aa24e4184be85c1ba627d8096204a6ac0d63bacaeb9f769790b。允许派生签收这两个 pytest 结果。正式受监护 campaign 终态暂缓改账。

## 终态证据缺口

472 个完整样本，最坏 gap 54.296 ms。最后 thaw 1105673916347208，完成 1105673916448157；下一 freeze 返回 1，异常 1105673930201758，早于期限 1105674016448157。未录 systemctl stderr，失败原因尚未实证。watchdog 报 already_exited、monitor_channel_closed、before/after=null、signal_return_ns/thaw_return_ns=null；其入口时标不证明发送了信号。outer-wait 保留 quiescent_monitor_failure、natural_retirement=null，pidfd_exit_members=0。两层实际 wait/EOF 与有界排空均有各自用途。上轮 removed_after_exit 要求最后 thaw、固定组、全部成员及子组闭包无新 fork/迁移盲区、全部固定 pidfd 内核退出、实际父 wait、原组移除且无替换。最后三个成员计数、leader 退出、路径消失无法补出这些证据；另一路要求锚定组实读 frozen=0/populated=0，原件也无此读数。

## 两次只读签收

固定本轮 pins，使用两个独立新进程与两个新输出目录。每次从原始 wire 重新验证 framing、顺序、大小、摘要、EOF，原 selector 的两个唯一 nodeid 各有完整 passed setup/call/teardown。交叉核 inner 与 outer 原始 wait，stderr 长度与排空、git 前后同字节、锁/设备及实测资源。按原 verify(packet,worker) 复算 conversion/write/observer/audit/camera/clean 与 62 个有界真盘对象；禁止跟随链接或引入后来重建文件。另从原 disk-watch 复算 472 条时标与 freeze 失败，检索已有同期可信并可绑定同一实例的 anchored events 或完整成员退出回执。两份 sidecar 原因明确标为 pytest 两项 PASS、监护终态证据不足，并列两套退出/覆盖口径。只映射指定两个节点，原 05 路径和 reason 原样保留。若找到同期缺件，先独立验证及复核原条件再另签；不新造回溯证据。

## 私有监护修订与负控

以同锁、同 --collect 范围的无业务自然退出屏障构造下一次 freeze 与 exit 交错。应优先让受控 workload 发出完成且双流已封存的握手，由专用受控监护者在完整闭包可证时持有可信终态见证，或通过可靠存活的原组 events 锚实际观察双零。只有真实证明可用的路径才实施。保存 freeze 命令 rc、两流限长摘要、进程 wait/pidfd 与锚定组前后原始状态。若选择 removed_after_exit，逐成员持久化固定 pidfd 的退出及子组闭包，且须用实际 OS 约束或完整生命周期事件证明最后采样后无遗漏的 fork/迁移；轮询抽样或只延长 FD 寿命不充分。业务期间任意 freeze 错误仍触发原受保护停止，现存组且 frozen=1、活后代、重名替换、读错、成员在退出前 fork/迁移、假 EOF、错序 deadline 或缺回执均拒绝。对照正常自然退出及故意晚退/遗留成员；证明旧拒绝、新签收与新拒绝路径，两次独立冷读。原 100 ms、750 ms、1800 s 及真实磁盘限额照旧。

## 止步与后继

本轮仅为 05 既有原件制定读回计划，新增判据不得追溯适用于 05。若同期证据仍有缺口，在无业务正负控和同负载资格签收后，单独请求 06 是否为补齐监护授权重跑；本轮不启动 06、不重复 05，不改变原节点或正式分母。

## 输入 SHA‑256

- `1bc8ed4ef3277309172d9300a447be5c751feaf7668bdbd7e0239aedff8ff203`  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-real-disk-retest-development-05/workflow-failure.json`
- `d0d75cf5a1006fade601007e48c211310323c77cd621e4b250cb27d281bef4a5`  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-real-disk-retest-development-05/admission.json`
- `df5b2ce5cd96c9f785343294fa96c5c5dcdaa40db6b05fe04aa07555a39efdf3`  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-real-disk-retest-development-05/standard-07/outer-wait.json`
- `652bfb605313000cbab82da805dbc246f993d083ce728a131dfbf3a83343c790`  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-real-disk-retest-development-05/standard-07/disk-watch.jsonl`
- `c1dbc6541184316255d0566aa0e9021bb1f43606061d090dae967348b539c803`  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-real-disk-retest-development-05/standard-07/wire.bin`
- `617851011be02ac64a773cf8f1eaf1971c691042fd9b5c906e2619f53600e562`  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-real-disk-retest-development-05/standard-07/supervisor.stderr`
- `7fe97f073d83aa31dd50076128e5617ef1f088e0aa9d62c089d9182a3fc06b18`  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-real-disk-retest-development-05/standard-07/real-admission-after-controls.json`
- `e3c8629a2bac1be2d525c991401eabd6dd19625db5be6a906316be351b3b34ce`  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-real-disk-retest-development-05/control/outer-wait.json`
- `c352e08a24bbd16881c671caafa37f594de44d9c88ff123b9f812df798acc3cd`  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-real-disk-retest-development-05/threshold-control/threshold.json`
- `ae93bdb5ab13a07e6680c1d9ebae37bff8cf77f81f170728e38a6031193af70a`  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-real-disk-retest-development-05/git-before.json`
- `ae93bdb5ab13a07e6680c1d9ebae37bff8cf77f81f170728e38a6031193af70a`  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-real-disk-retest-development-05/git-after.json`
- `20a9dfd9a467b6895e643fd21ec3d57e9cbd8f5b338e48bb10580855166d6f82`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-current-5192-standard07-natural-scope-reclaim-20261204/plan.json`
- `fa481eb808ec9fb16b0d839382a5afa8c4236f28975e7bc5dde7295a10db9b0c`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-current-5192-standard07-quiescent-retest-04-20261204/plan.json`
- `52e9bdab705dacc9b55441a83ef9c2d22b0111246491010e63f48c68a2d98829`  `/tmp/bigsmall-standard10-bounded-driver-01/run_standard07_quiescent_scope_v3.py`
- `f48c1b35d29fcb3549d05bf7e46c6c4d01b8cdc9f808a6caa63ad90317a2e9a2`  `/tmp/bigsmall-standard10-bounded-driver-01/standard07_quiescent_lifecycle_v3.py`
- `a62bf6aa90d7694acf11f51a7fd88ddfc5d3240ecca2bfa749fe9ea40f4fd37c`  `/tmp/bigsmall-standard10-bounded-driver-01/standard07_terminal_streams.py`
- `82c488bb994296fbeed3f4a80b8ba9d3255d413bbc5eda84b639af50a37a7853`  `/tmp/bigsmall-standard10-bounded-driver-01/standard07_disk_wire.py`
- `8d26fa9a9ff30c98106028b97e106a7cc9d0c0d2ad3a56a8092136ee21e8a941`  `/tmp/bigsmall-standard10-bounded-driver-01/run_standard07_disk_worker.py`
- `628b5351c83b139f2d12324069a3e213ed7cb71b2f322c128bc6bd9d3dd8961b`  `/tmp/bigsmall-standard10-bounded-driver-01/read_standard07_quiescent_retest.py`
- `cf1b09070620bcf9d2a15b59269a0bd64ace65e67cbbaa80ba994b9bb8a75923`  `tests/test_native_observer_failures.py`
