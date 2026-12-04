# Standard‑07 终态握手的无业务资格验证

## 范围与输入

05 的两个真实 pytest PASS 与监护终态分开保留。父计划中移除后成员退出证明仍缺。上游提供的发布 commit 6aa858f554aa2a7f115592bd27ba604bd540bbf1 与冷读摘要 bee340b08911f8c15c58bd8ce3f56298c243654abce860485a0a08885d6df28d 作为交接引用；本规划 checkout 未解析该 commit，执行前从签收源复核两项，不将其列为本地实算 SHA。本轮只资格验证无业务机制。

## 固定入口与信道

在新私有目录冻结 sibling gate、host reader 与静态允许的唯一原命令 /trusted-tools/standard07_disk_guard.py control 的 SHA，禁任意 argv。相同锁、bwrap/user/PID/cgroup --collect、只读工具与私有 /witness tmpfs；原 READY 和单字节 ! 首次放行照旧，只允许一次。gate 以固定 argv 启动一个原 guard，子 stdin=DEVNULL（实际核 fd0），原 stdout/stderr 直通原宿主两个有界 PIPE；仅旧 READY 走原入口，终态标志不进数据流。分别核 waitpid 子 PID、原 status/signal 和单调时间，失败退出不得发成功标志。

## 独立终态端点

gate 持单线程身份，启动前生成本次 scope 唯一 nonce 并绑定 unit、gate start_tick 与内外 PID 对照。原 guard 存活时不可伪造标志：先实证权限分隔，或在其退出且已证明无后代时用未向其继承的 gate 私有认证密钥对规范字段认证；单独公开 nonce 不是认证。预开目录 fd，固定文件名、≤4 KiB、独占创建临时叶并原子不覆盖发布，拒绝预占或重复。字段含协议版本、nonce、阶段 WAITED、原命令摘要、worker pid/wait status、开始/结束时间、gate namespace PID/身份。gate 随后仅等另一个固定退出字节（与 ! 不同），拒绝重复/错序或 EOF。

## 冻结读与最终退出

宿主保持原 100 ms 完整取样及独立 watchdog；在实证 frozen=1 时逐进程核 unit/inode、根/namespace、PID 与 start_tick，检查无子 cgroup、无原 guard、无其他后代。只经固定 gate root 的 /witness 锚定 dirfd 读固定叶，O_NOFOLLOW，普通单链接、原挂载/dev/inode，大小与前后 stat 一致。逐项核认证、时钟及状态，成员前后两读相同并固定全员 pidfd，签收真实 thaw 后才发退出字节。原 cgroup 中除 gate 外的 bwrap/init/reaper 每个均需实证为预期只读二进制、仅 wait 的可信角色；单次查看进程名/wchan 不足。gate 创建原 worker 后、标志前启用经验证的单线程终态限制，覆盖 fork/vfork/clone/clone3/unshare/setns，结合退出段最小允许调用和不可写 cgroupfs/不可委托迁移，禁止 exec 注入、遗留委托 FD 与异步派生。其余成员及外部迁移同须证明受限；无法证明时只能签握手传输，完整回收需直接实读同一锚定组 frozen=0/populated=0。原组已移除仅在完整无派生/迁移盲区、全部固定 pidfd 真正就绪退出、同组未替换及真实父 wait 后单列 removed_after_exit。保留双 EOF 和原 wire/解码与独立 watch 信号记录。

## 验证与预算

两次独立新目录正控，覆盖退出很快与受控迟退，核实际 READY→放行→唯一 guard wait→冻结核验→thaw→二次释放→父 wait/双 EOF 序列，解析原 196 B 类型结果及原 guard 语义，记录每项实际长度。负控含提前 release、非零退出/信号、早退、遗留后代、隐藏线程、新 fork/迁移尝试、假 marker/旧 nonce/错时标/替换叶或 mount、读取不完整、冻结失败、活 pidfd、同名组替换、超时与流截断。负控必须实际命中对应拒绝条件，失败始终归于真实阶段。监护失败有界独占止损，释放尾段≤750 ms且不延长原墙钟；32 GiB 真盘、30 GiB 总量、10 GiB 保底及 256 MiB 波动、8 MiB 单件、48/64 MiB 和原时限不变。留存新 controls 的原件与双冷读；若具备完整闭包才可请求另轮评估 06。本轮无业务，无 06，握手结果不能回填 05。

## 输入 SHA‑256

- `f26d7cd57bc7d4b7b3c84e9e899dba947ef0d461e236b4c67998e787e6d0060f`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-current-5192-standard07-terminal-freeze-race-20261204/plan.json`
- `df5b2ce5cd96c9f785343294fa96c5c5dcdaa40db6b05fe04aa07555a39efdf3`  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-real-disk-retest-development-05/standard-07/outer-wait.json`
- `652bfb605313000cbab82da805dbc246f993d083ce728a131dfbf3a83343c790`  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-real-disk-retest-development-05/standard-07/disk-watch.jsonl`
- `c1dbc6541184316255d0566aa0e9021bb1f43606061d090dae967348b539c803`  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-real-disk-retest-development-05/standard-07/wire.bin`
- `e3c8629a2bac1be2d525c991401eabd6dd19625db5be6a906316be351b3b34ce`  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-real-disk-retest-development-05/control/outer-wait.json`
- `c352e08a24bbd16881c671caafa37f594de44d9c88ff123b9f812df798acc3cd`  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-real-disk-retest-development-05/threshold-control/threshold.json`
- `ae93bdb5ab13a07e6680c1d9ebae37bff8cf77f81f170728e38a6031193af70a`  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-real-disk-retest-development-05/git-before.json`
- `ae93bdb5ab13a07e6680c1d9ebae37bff8cf77f81f170728e38a6031193af70a`  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-real-disk-retest-development-05/git-after.json`
- `8ae8eb2abeef4b1f4656b5fc9558c48fcbba167e2d1b675fa4b1877ff40434ea`  `/tmp/bigsmall-standard10-bounded-driver-01/standard07_positive_control_entry.py`
- `32b49eae6628be2af9bd81841fd5f91258c874fe76202270beb5fe0d2dfcdd6a`  `/tmp/bigsmall-standard10-bounded-driver-01/standard07_scope_entry.py`
- `963f24f57f1746e8da2fc1ff30af813126632d0735bcb6b3a551cfaaa64bd858`  `/tmp/bigsmall-standard10-bounded-driver-01/standard07_disk_guard.py`
- `52e9bdab705dacc9b55441a83ef9c2d22b0111246491010e63f48c68a2d98829`  `/tmp/bigsmall-standard10-bounded-driver-01/run_standard07_quiescent_scope_v3.py`
- `a62bf6aa90d7694acf11f51a7fd88ddfc5d3240ecca2bfa749fe9ea40f4fd37c`  `/tmp/bigsmall-standard10-bounded-driver-01/standard07_terminal_streams.py`
- `f48c1b35d29fcb3549d05bf7e46c6c4d01b8cdc9f808a6caa63ad90317a2e9a2`  `/tmp/bigsmall-standard10-bounded-driver-01/standard07_quiescent_lifecycle_v3.py`
