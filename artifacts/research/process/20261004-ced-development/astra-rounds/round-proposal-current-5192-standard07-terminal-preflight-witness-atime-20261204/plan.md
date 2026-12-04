# Standard‑07 启动证据叶读取与 atime

## 发生位置与证据

原 preflight 内部退出 0，4240 B wire 解出 7 记录，双 EOF，相机零步/指令/云；68 个采样、最大间隔 44.376 ms，6 个历史 pidfd 已固定（读失败前已有 3 个退出）。宿主在最后 release 之前、第二次解冻之后用 confirmed.evidence_file 读 WORKER_STARTED；before == after 与长度共用一条拒绝。两次 marker/challenge 已观测，但外层 −15，监护通道关闭后回收剩余 3 成员。失败收据无逐字段 stat/长度，不能确诊 atime。普通 /tmp 的独立读仅支持假设；须验证真实 tmpfs 及 Python stat_result 比较粒度。

## 同布局独立对照

新无业务目录、原同租约 bwrap/user namespace/私有 tmpfs、权限和挂载选项。制作规范≤4096 B 的 WORKER_STARTED 对照叶；按可重复的方法预置较旧 atime，记录确切时间分辨率、旧比较结果及各 ns 字段；另保留自然产生时间的对照。使用原 anchor 和原 reader 测第一次普通 read 前后 fstat、内容 SHA 与长度，独立记录 gate/cgroup 冻结状态、dirfd/叶 mount id 与 pathname 绑定。随后在新同内容叶试 O_RDONLY|O_NOFOLLOW|O_CLOEXEC|O_NOATIME，核实际成功、无 atime 改变及全部稳定字段，权限不足/unsupported 原样拒绝，禁止回退后假称已免更新。若同环境不能解释旧复合断言，保留原次原因未知；如出现其他字段或长度变化，停本修订查因。

## 限定宿主修订

仅新私有 driver 负责新增的启动证据叶；原 gate、通用 marker/attestation reader、worker 和 wire 保持冻结。把启动叶读取移动到第二次真冻结且 challenge 已核实的回调，使用与 terminal marker 相同的已锚定 /witness dirfd，禁止解冻后再按路径取证。原系普通单链接、0<size≤4096，按 fd 与锚定目录核 dev 与 mount id，读前后比较 dev/ino、mode、uid/gid、nlink、size、mtime_ns、ctime_ns、分配块等稳定字段；读后以 nofollow dirfd lookup 再核叶仍等于原对象。len==size、规范字节、完整读取、原 schema、nonce/命令/worker PID、tick、PPID及历史 pidfd/namespace 链均须成立。优先经实测可用的 O_NOATIME 保持 atime_ns 也相等。若选择另行明确登记的普通读分支，唯一允许变化的是 atime，独立保留前后值，禁将 O_NOATIME 的失败作为运行时降级触发器。两种策略在下一次 preflight 前固定其一。

## 拒绝与再预检

在独立小型夹具以受控屏障制造真实同长改写、换 inode/链接、chmod、截短、跨 mount、错误规范字节、PID/tick 不匹配及无第二次冻结的读请求；按预期字段或身份拒绝。保持 100 ms 和所有 G43 角色/全部历史 pidfd/真实双零规则。另建 standard07-terminal-handshake-preflight-06-02，按原兼容性入口一次执行，全程真实父/子 wait=0、原双流完整、7 条真实预检记录、零物理/指令/云，加上二次冻结内同锚定启动叶、HMAC 成功、受限 release、全历史 pidfd 退出和实读双零。两次独立冷读且原失败字节不变才可报告兼容性通过。05 的两个真实 PASS 与终态证据缺口原样，06 业务未运行；本轮禁止启动或入队业务，账本不动。

## 输入 SHA‑256

- `fdb7fcdd5326641b6d5efa2936a674880e0ebb87e5341695d1076f9b79c63033`  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-terminal-handshake-preflight-06-01/disk-watch.jsonl`
- `6bc353d82c9abb6b798aa569b87668c61738f460366d4c2476f2a74d19880373`  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-terminal-handshake-preflight-06-01/failed.json`
- `d36022317984f3bb0c9c66566ce76e4e0abcb517c4a5199594bd361c68404041`  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-terminal-handshake-preflight-06-01/scratch-before.json`
- `723b025bba12b012f076d760fff35925e475bd2fbcb7cf1b6941533e59e3782a`  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-terminal-handshake-preflight-06-01/supervisor.stderr`
- `93707567106fd11dd001f25fe01369391b1747283a00e840384d1a9fbb25678d`  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-terminal-handshake-preflight-06-01/wire.bin`
- `63006e161d1789c6858137034d2902f136d4bbd320107f1deff543fb43eaa7c4`  `/tmp/bigsmall-standard10-bounded-driver-01/run_standard07_handshake_06.py`
- `52c2827cee40431403854d65dac200cb07ae8250edfc3aa7985ca3ff923618a0`  `/tmp/bigsmall-standard10-bounded-driver-01/standard07_terminal_gate_06.py`
- `92b1624e863f5a6a65220d87cbf5f75aa1bd31a932ff5b5e809ff260e1d7e764`  `/tmp/bigsmall-standard10-bounded-driver-01/check_standard07_terminal_handshake_v3.py`
- `581727b7290436306f732d5089e21b84aee06bdf5fc43d7a54e7c90a1f26776e`  `/tmp/bigsmall-standard10-bounded-driver-01/read_standard07_terminal_handshake.py`
- `e754db27c6a2f0219fba4cf101449c33c69283dd731eab0de79df7dd1c9e1a26`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-current-5192-standard07-terminal-handshake-attempt06-20261204/plan.json`
- `df5b2ce5cd96c9f785343294fa96c5c5dcdaa40db6b05fe04aa07555a39efdf3`  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-real-disk-retest-development-05/standard-07/outer-wait.json`
- `c1dbc6541184316255d0566aa0e9021bb1f43606061d090dae967348b539c803`  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-real-disk-retest-development-05/standard-07/wire.bin`
