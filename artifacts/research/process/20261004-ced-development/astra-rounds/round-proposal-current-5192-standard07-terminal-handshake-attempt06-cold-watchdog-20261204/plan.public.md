# Standard‑07 第六次补测的看门狗冷读

## 实测与错误位置

唯一原两项已运行。06 原业务 wire 2143772 B；保留原 73 条、62 实物、六分支/六阶段与零步供独立全链复核。两份 outer-wait 均为自然双零，worker 与 parent 0、双 EOF。业务释放至证明 7404398 ns，历史五个 pidfd 已退出，末态三成员全退。首次 side reader 在 control 的 terminal() 判据要求 watchdog.disposition 等于 already_exited，因而未完成签收。verified-cold-a.json 为 0 B。保留其 stderr 和所有原件。此次只修复读取规则，无须重跑任何业务、资格或控制。

## 精确分支

核 06 control 的 natural_retirement.invocation=[本机调用标识]，group_device_inode=[本机 cgroup 标识]；业务分别为 [本机调用标识] 和 [本机 cgroup 标识]。实际字段是 observations[-1].events。两处均 frozen=0、populated=0，descendants="0"，remaining_mapped_members=[]，registered_members=known_members_exited=3。watchdog_terminal 自身未嵌入 invocation；以不可变启动 argv/unit、outer pid/tick、采样流及监护实现的注册回执核验链绑定：启动时已比对 watchdog PID、boot ID、leader tick、scope dev/inode 与 mount。区分持久化原字段与代码保证，禁止用两个同名阶段或另一任务的双零证据拼接。保留 natural_retirement 主证明与全部历史 pidfd。新分支只接受 phase=recovered/reason=monitor_channel_closed/deadline_ns=null 且 before=after=真实双零、disposition=observed_empty_and_thawed，signal_return_ns、thaw_return_ns、refreeze_confirm_ns、observed_thawed_ns 均 null。pidfd_exit_members=0 是 watchdog 未走发信后成员核验分支；不能代替宿主的五个退出。signal_started_ns 是 recover 入口时标。核两处 parent_waited_ns≤verified_at_ns≤signal_started_ns，watchdog 入口/耗时落在原收尾界内。保留原 already_exited 分支仅用于同级真实消失、内核 leader 退出、无干预且独立宿主双零等原证据全部成立。不能仅用两个字符串的宽松成员检查。

## 预算收盘

旧账最后为 stopped/cold，未释放 8388608 B。先在原独占 lease 内以只读原始 supervisor wait、冷读退出 rc/时标、PID/start/退出或可核的直接父 wait、无存活 writer/导出/删除打开文件/挂载与留存实际分配证明旧阶段终结。保留 0 B 输出与有内容 stderr 的实际分配并计入 resident，包括 managed OUT、冷读临时根、未完成输出。若缺完整证据，不冲销旧预留；可在持续全额计旧预留的情况下单独核算新预留是否可容纳。新账以旧账完整 SHA 和失败尾行作锚，用独立 sidecar 写明释放或继续收费理由；原账不追加。重新实测 30 GiB、256 MiB 波动、10 GiB 物理底线、原 RAM/inode 与各输出可执行最坏限额；两次冷读、负控、汇总分段串行，逐段收费/收盘。业务启动时的 5255168 B 余量不作为现时预算。空间不足如实停止。

## 验收操作

仅新增有界私有 reader 及独立新根，原读取器/来源/provider/harness 均固定。先复现旧断言，构造缺 before/after、非双零、SIGTERM/超时/强制 thaw、scope 身份互换、时序不符、历史成员缺一个、假 EOF 和 MAC 错误等负控；保持原合法分支回归。使用两个全新进程、各自空缓存、只读原件依次冷读，重新核实际同锁资格原件、账单、Git 前后逐字、采样期限、挑战认证、原 wire 解帧、数据/文件路径白名单与 62 个 ext4 物证、两个唯一 nodeid 与六阶段、零步和全部角色退出；保留各自 stdout/stderr/rc/峰值与规范结果摘要，两个结果逐字一致。禁止打印挑战秘密。仅在此后新账本按冻结 32 selectors/5192 个唯一节点逐一与旧账核对，两个具名 reset 用例 FAIL→PASS，其余 5190 完全保持，得到 5178 PASS/14 SKIP/0 FAIL。单独注明 05 原历史及 06 首次冷读失败；正式研究结论不变。此轮只存计划，不运行或入队。

## 输入 SHA‑256

- `44a2e3e6324dcddca5910eef1d2545d745d03f386e0481d8d5dd121448d0fac5`  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-real-disk-retest-development-06/control/outer-wait.json`
- `82e10efb6c5290d99db00b365b3e754089fad133d0b2fa335f62136af96f6ae4`  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-real-disk-retest-development-06/control/disk-watch.jsonl`
- `08a5cdc0a086c5c65ddf783b06d1b2159954341d635dee3759a2f21e781210cf`  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-real-disk-retest-development-06/standard-07/outer-wait.json`
- `c071e9d2ce95ce8153abb90ea51647f27d24c5c187d22bb616dd22f1979bd8f8`  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-real-disk-retest-development-06/standard-07/wire.bin`
- `a7c7eab2ed08f0818dfd3fe53d1f242c537c12b961dbe82341f6a109ada1ae07`  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-real-disk-retest-development-06/standard-07/verified-cold-a.stderr`
- `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-real-disk-retest-development-06/standard-07/verified-cold-a.json`
- `a0c952e6c916eeddea6efbc373c22933c4a682c24db3990fe95d53f58729bb72`  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-real-disk-retest-development-06/standard-07/disk-watch.jsonl`
- `7d2f2f86f18bfb1db55c3c6d535ec97a14a4c763ab1e2fcfdd21d6ea57d5a217`  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-real-disk-retest-development-06/standard-07/transport-verified.json`
- `94280707d55996671e16f453041358c035f3c7a6a034a507f6e655ffe748465d`  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-real-disk-retest-development-06/standard-07/evidence/phases.jsonl`
- `b548162cfc5040c76ed655c83985c1c4c09d69e673c9955953568653d13fdf40`  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-real-disk-retest-development-06/standard-07/evidence/junit.xml`
- `6ec32987797ecaf6d4dab9a43cc510276c58448f1add14c12738546ca906fee6`  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-real-disk-retest-development-06/standard-07/real-admission-after-controls.json`
- `ae93bdb5ab13a07e6680c1d9ebae37bff8cf77f81f170728e38a6031193af70a`  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-real-disk-retest-development-06/git-before.json`
- `ae93bdb5ab13a07e6680c1d9ebae37bff8cf77f81f170728e38a6031193af70a`  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-real-disk-retest-development-06/git-after.json`
- `ab5011e0a9487a7859d31e3ee7b40b82c7e9fadd19450232b5e4230fb805c40c`  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-real-disk-retest-development-06/harness.py`
- `efa1bc9016fdc33854eafdfb739b1356f028bc39800dc327fad1e87522eb075c`  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-real-disk-retest-development-06/threshold-control/threshold.json`
- `52ab54e308fa1ddb55a75f1c95806d1b55be9beaf0d907da0c394e62e52c0279`  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-real-disk-retest-qualification-06/verified.json`
- `715b27d0392c4a8add449a8b5bf92c12deaac3ee1309d4164022351221d72c85`  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-real-disk-retest-qualification-06/authenticated-controls.json`
- `007cb1eb91c2a20e4eed3c2f9cd05b01c229bd27d684a55b526d7cf890209fef`  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-real-disk-retest-qualification-06/joint-cold-a.json`
- `007cb1eb91c2a20e4eed3c2f9cd05b01c229bd27d684a55b526d7cf890209fef`  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-real-disk-retest-qualification-06/joint-cold-b.json`
- `c5221e368ae3736b81bb8cf1d84c573258caa4165b160286629815bfa0b3d399`  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-real-disk-retest-qualification-06/threshold.json`
- `b5b61d9526e3a529db7b061e4c3c3b205a63ac34b946e346d483904197e46986`  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-attempt06-serial-ledger.jsonl`
- `f2a56872614de1b07f3c19bdabdbafdf888bc87795fc155f4c1c209b2b3f88c5`  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/terminal-node-reconciliation-05/cold-a.json`
- `9539207fe23c35d76378a52935fce52bf2112896a7edc8bd658652d66a1f0248`  `/tmp/bigsmall-standard10-bounded-driver-01/read_standard07_handshake_attempt06.py`
- `f48c1b35d29fcb3549d05bf7e46c6c4d01b8cdc9f808a6caa63ad90317a2e9a2`  `/tmp/bigsmall-standard10-bounded-driver-01/standard07_quiescent_lifecycle_v3.py`
- `5f9fd2f46c134055f1e89ad3ba48e14fc2ef154c8d7216fa5f0d700c3631e9f7`  `/tmp/bigsmall-standard10-bounded-driver-01/standard07_serial_budget.py`
- `040e1050945c66417c27b148be5b28454958431eaa368635734a0014730c96fa`  `/tmp/bigsmall-standard10-bounded-driver-01/read_campaign_after_standard07_06.py`
- `9540870efd9a48fe24ed66f83e42b4da75cb15a5ceb6b9c5d741990e82e836cd`  `/tmp/bigsmall-standard10-bounded-driver-01/run_standard07_handshake_06_v2.py`
- `ac3eb528132a946c90699f0f56d6d082e2eecd0a13cb1e9a1e718e56b90ed062`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-current-5192-standard07-terminal-handshake-attempt06-serial-budget-20261204/plan.json`
- `9464bb5f5d57e2792b392cf36c5777412b47dae904004944658b56ca957c8d4a`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-current-5192-standard07-terminal-handshake-attempt06-resume-20261204/plan.json`
