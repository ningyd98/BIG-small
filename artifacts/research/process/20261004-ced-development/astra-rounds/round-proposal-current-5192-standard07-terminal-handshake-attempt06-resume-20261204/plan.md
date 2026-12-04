# Standard‑07 第六次业务补测的恢复条件

## 判定

RESUME_ALLOWED_SUBJECT_TO_PARENT_GATES。已签收独立非业务兼容性前置。两次冷读逐字一致；4240 B/7 条、两层退出 0、双 EOF、0 步/命令/云，实际 cgroup 双零且历史 6 个 pidfd 全退出，68 样本最大完成间隔 46.330868 ms，release 至核实退出 7.660373 ms。兼容性预检核实 namespace 父子与 FD、HMAC，以及仅在 preflight 模式发布并在第二次真冻结时读取的 WORKER_STARTED。同 tmpfs 时标及 12 个拒绝对照、1 个正对照附输入清单。旧 06-01 的外层失败和 05 的真实 PASS、监护缺口原样保留。

## 复用范围

复核下列 SHA 及父计划全套 pins、相同 venv、bwrap、挂载与运行时身份；在其完全吻合时，06-02 可作为 gate 插入后兼容性的既有实证。正常业务入口若按原配方仍执行 routine preflight，照原运行；独立兼容性试验无需另行重复。任何变化导致适用性不能证明时，停止晋级。现尚无 06 业务终态。

## 同租约启动门

在同一个独占业务 lease 持有期间按父计划重做三门，每次新空目、新 nonce/挑战，固定 scanner、gate、driver 及资源配置。第一门为一次无插桩 full load，连续 20 个完整满载样本，每个 ≥4 进程/19 任务/242 逻辑 FD/914 VMA，周期及完成间隔 ≤100 ms 且保留实际可运行机会。第二门为 8 MiB 每件真盘正控，真实 READY→wait→双冻结 HMAC→双零/全历史 pidfd/双 EOF；同租约另跑非业务错 MAC 和提前 release 负控并要求真实拒绝。第三门为 48 MiB 实际达线、64 MiB 上限、信号到回收 ≤750 ms。把每一门的真实终态及时间写入独立收据，确认全部结束合格早于业务 READY/放行；不能以 06-02 或旧资格冲抵。异常停、保留原件，不自动重试。

## 唯一业务与时限

新 development-06、空私有 ext4 叶，以及未占用的 disk07-06-before/after，三库只读 Git 见证。真 32 GiB 产品门、30 GiB 总量、10 GiB 物理余量、256 MiB 波动、4 GiB 零 swap、原 CPU/PID/锁。新作用域先固定 unit、根、outer、pidfd 与首次 poll，独立看门狗启动且首轮完整 census 成功才首次 release。一次原有序 tests/test_native_observer_failures.py 的 test_reset_conversion_failure_vetoes_first_step_and_keeps_original 和 test_reset_source_failure_vetoes_first_step_and_keeps_partial；冻结 worker/selector/参数，stdin DEVNULL、原双 PIPE、有序 wire。上次完成+100 ms 为绝对监护期限，1800 s 业务墙钟包含冻结，终态以 min(业务绝对 deadline, release+750 ms) 为截止。无硬件/API。

## 接受与改账

业务以首次 READY、固定 outer poll、已启动 watchdog 和首次完整 census 成功为放行条件。终态按父计划验证两次真冻结、挑战 HMAC 认证的 WAITED 及成员闭包；以 WAITED 的固定命令摘要、wrapper namespace PID/start tick 与真实 wait，关联全程 census 的 worker→guard→audit 身份链、冻结 selector 及原 wire。WORKER_STARTED 只作预检兼容性证据。原 worker wait、父 wait 都为 0，双流限长无截断/双 EOF。原 cgroup 实测 frozen=0/populated=0 且全部历史固定 pidfd 核实退出；绝不以末态三成员代替历史全集。独立双冷读 06 的 73 条 wire、62 实物、六分支、零步、两唯一 JUnit PASS/六条阶段、资源/三库与真实授权链。5192 节点逐项比对，唯一允许变动为上述两个 FAIL→PASS；条件满足才由 5176/14/2 更新至 5178/14/0。05 不追认。本轮仅存计划，没有运行、排队或实施。

## 输入 SHA‑256

- `e754db27c6a2f0219fba4cf101449c33c69283dd731eab0de79df7dd1c9e1a26`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-current-5192-standard07-terminal-handshake-attempt06-20261204/plan.json`
- `cc8c5e56fea02d4cb2ad91f6d258d89ac2e03e33275153fa33ddc59ce26c4790`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-current-5192-standard07-terminal-preflight-witness-atime-20261204/plan.json`
- `6bc353d82c9abb6b798aa569b87668c61738f460366d4c2476f2a74d19880373`  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-terminal-handshake-preflight-06-01/failed.json`
- `e4b2b6333fcee89ae7ccb93dcdd3e269e6a7a6daf6493dc84696e32c0c0be4bf`  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-terminal-handshake-preflight-06-02/cold-a.json`
- `e4b2b6333fcee89ae7ccb93dcdd3e269e6a7a6daf6493dc84696e32c0c0be4bf`  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-terminal-handshake-preflight-06-02/cold-b.json`
- `b827225c7a795720f3a4a2c5698ed579129172398ec42436f09b5186bbab722a`  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-terminal-handshake-preflight-06-02/compatibility.json`
- `6b12010d097aac02efc938bb092350564cc05cae898cdbc6a43fc5b4e2b72e3e`  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-terminal-handshake-preflight-06-02/disk-watch.jsonl`
- `a43e9755eb5bc51a6abcb7b8f267888d6a36ff51f9a6c776dda56127b4709282`  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-terminal-handshake-preflight-06-02/outer-wait.json`
- `a7fa16444efbad1c0417f52621f20e2783fdff51a54e13b59d851caef021e8af`  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-terminal-handshake-preflight-06-02/transport-verified.json`
- `47b8ad950b4aa0c7d077addc6b8a13a3ae6d2f4fabaf93f341de380db18c7df0`  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-terminal-handshake-preflight-06-02/wire.bin`
- `0d407915512cbf11559c178584fa018e71cd0b10c17cde70170d3cb1c94579fd`  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-terminal-witness-atime-control-01/observed.json`
- `e74a9955b0e9bbdbd9cef2d69906c30cc9e05d7386c5fd6ce848dd8b115c8709`  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-terminal-witness-atime-control-01/rejections.json`
- `9540870efd9a48fe24ed66f83e42b4da75cb15a5ceb6b9c5d741990e82e836cd`  `/tmp/bigsmall-standard10-bounded-driver-01/run_standard07_handshake_06_v2.py`
- `ab0d02a6ae0b6f50d58aa8ae5f454ee26c7f26f7ddc9cbeb1fe49ed40c0861ea`  `/tmp/bigsmall-standard10-bounded-driver-01/standard07_started_witness.py`
- `010b521a8227bcdd0ec272d19e98164143139c707613dbc675972bb9e4cad8e2`  `/tmp/bigsmall-standard10-bounded-driver-01/read_standard07_handshake_preflight_06.py`
- `52c2827cee40431403854d65dac200cb07ae8250edfc3aa7985ca3ff923618a0`  `/tmp/bigsmall-standard10-bounded-driver-01/standard07_terminal_gate_06.py`
- `8d26fa9a9ff30c98106028b97e106a7cc9d0c0d2ad3a56a8092136ee21e8a941`  `/tmp/bigsmall-standard10-bounded-driver-01/run_standard07_disk_worker.py`
