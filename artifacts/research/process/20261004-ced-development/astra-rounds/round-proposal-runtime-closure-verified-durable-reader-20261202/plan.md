# SQLite 本地持久记录的重复校验复用计划

gpt-6.2-astra。基线 3cc4769643abf73aa447b86bd9650bf8c90a6fbb。历史试次 d3c4919f5ba178ee6cb70e952d6806fde1a0e4f7。

## 问题、证据与候选

- 完整复验的同进程来源覆盖 87 个项目模块。SQLite 真实公开锁分支对冻结值的两次独立读取分别产生 bootstrap 的 77 个 envelope / 9 次 bootstrap replay、监督的 210 个 envelope / 4 次 bootstrap 与 3 次监督 replay。R315 memo 依 ContextVar 和 token 识别当前解码所有者并在最外层 finally 清空；保留其现有生命周期。R365 精确 dict 快路及未达 5% 的 body-copy 候选均不重复实施。

- 唯一候选先限 SQLite 仓库、无私有作用域、无打开的 SQLite 事务、已存的严格 bootstrap/supervision 两种 local 行。每个实例每类别仅记一份成功验证的不可变原始字符串和规范结果；所有调用仍先取真实仓库锁并从当前数据库读取真实行。只复用相同数据对纯 detached 类型解码成功的结果。memory 后端、private-scope reader、写路径、公开通用 from_payload、其他类别、历史 legacy getter 均不接入。理由是已取得完整同分支 SQLite 证据，内存只有方法入口，未经完整证明不得向内存复制优化。

## 安全证明与停止点

- 实施前逐条核对 baseline/historical SHA 与调用边界。检查 VisualBootstrapRecord/VisualSupervisionRecord 本地 tag、LocalDomainEnvelope/_from_local_payload、LocalEnvelope.from_payload、_semantic、_validate_nested_local、_original、_decision、_transaction 及所有可达 helper 的外界依赖。只有当重用的是纯内容校验，且无依赖活动 issuer、注册表、时间、进程身份、可变策略、资源内容、动态模型或隐式副作用的步骤被省略，才允许继续。静态常量/构建版归属列入证明。不能证明时停止候选并交付首例反证，禁止为追求命中扩展信任面。

- 单独核实 _local_scope_for 每次仍先作真实 PID/thread/native thread、active、repo、view/session/worker 绑定。真实 owner 及租约/epoch/generation、取消、角色、原始来源、有效期限、publication 身份和事务确认等判断仍由原调用者逐次执行。缓存既不建立授权也不判断实时有效性。用既有 registration/foreign thread/copied context/过期/取消/交接/伪造引用的负例核对该边界。若真实状态需每次在 codec 内查询，则该路径必须继续全验。

## 数据边界与实现约束

- 只在 local_event_repository 装饰器的真实 scope=None、锁内读取分支显式启用。冷读先获取当前行的 task_id、record_key、category、原始 TEXT 和所在连接身份；对 key/归属或形态不满足新条件的情况走原行为。不得提前使用 memo 判定 missing、异常、legacy fallback 或 private scope。选择现有 SQLite SELECT 的该行作为与原实现相同的读线性化点；一次读取后将该次实际取得的 raw 交给校验/命中路径，不二次 SELECT 制造不同快照。并发外部提交在下次读取可见。

- 实例本地不可公开注入的成功记录，最多两条、总 UTF-8 计费 ≤8 MiB（原始及规范字节累计），超限走旧路。身份至少含进程、确切仓库实例及其当前连接、类别/期待的精确 local 类型、实际行 task_id/key、逐字相等的原始 TEXT，不能单用摘要/rowid/revision。成功且精确 local 返回类型/原始→规范结果绑定成立后才发布记录；保守限定 canonical==raw 的已有规范行。存不可变文本，不存调用者持有的对象、可变 dict、owner、session 或活视图。命中仍创建全新且确切 local 子类的 detached carrier，其 json/属性/动态校验行为与完整解码相同。私有 materialize 机制必须只消费库内真实成功条目；不得添加公开的任意 bytes→信任构造器，也不得误用 legacy _from_verified_json 返回基础类型。

- 写入、缺行、连接变化、关闭、fork、打开事务和 private scope 采用保守失效/绕过，禁止缓存失败、未提交值、rollback 结果或写入期间的 view。明确证明 A→B→A 时新 A 若完全相同仅内容可复用、其余动态检查照常；若无法证明则用 SQLite 变更代和连接 total_changes/data_version 作为附加失效并分析并发快照，或遇此问题另立计划。PID 与实例/连接切换时旧记录不可用。保留原 JSON 解析/异常优先级、错误消息、畸形输入的既有行为和锁顺序。

## 离线 RED/GREEN 与实施范围

- 先基线 3cc47696 独立导出核验，G3/B0 原生观察等重负载优先结束。真实冷库原件只作输入；各用独占副本。复用已通过来源复验的入口与完整 87 模块类比核验方法，独立核对新基线；观察只针对局部 code，禁止弱化 domain/lock/输出断言来制造 GREEN。结构 RED 为同键同字节第二读仍进入完整 domain codec/replay；候选 GREEN 为首读完整成功、每个第二读完整 replay 0、公开 getter/锁检查各 1、两次输入输出 SHA/子类/语义相同且为独立对象。分别验证 caller 修改返回的 payload 或强行破坏一个已交付实例不污染下一次读。

- 负控在独立 scratch 的已关闭副本上由外部连接预置变异，正常 getter 恒用真实分支。覆盖一个字节 S3 历史 prestate、bootstrap 历史字段、lease/epoch/source/receipt 交叉不一致、外部更新同 key/revision、删除/合法 fallback、错误类型、合法下一版本、原文不同但 JSON 等价、无效后重复、事务内读取/rollback、独立 repo/连接、关闭和重开。切换/污染不得误命中，合法缓存对象不能使历史引用通过 live 检查；结果和错误按未改 baseline 判定，缺少合法 private fixture 则复用既有真实测试并记录边界，禁止伪造私有权威。缓存内容始终限纯软件开发验证。

- 产品范围仅历史确认的 public dispatch 选择及对应 SQLite 内部读/缓存生命周期，必要的最小专用测试；源码未经归属证明不改。R315 memo/validation、worker/lease/owner、原计时/现场约束不变。基线与候选做各 3 组配对，顺序 AB/BA/AB，各组分别新 repo 对两类作冷/热两读。预登记每类候选热读 CPU 中位≤基线 50%，两类合计冷+热 CPU 中位≤基线 80%，任一类冷读中位≤基线 115%，取真实墙钟/CPU、负控语义、单项起止与来源清单。最大6个配对子进程各45秒，性能阶段总240秒含清理；轻型负控另限总180秒。失败不调门槛、不重复原长节点，停止候选。

## 两原节点及独立预算

- 只有离线结构、性能、负控、已有相关软件回归和隔离来源均通过，且新的失败先由 Astra 复核，才可实际验证受益路径。SQLite UTC 原完整 nodeid tests/test_operational_runtime_closure.py::test_local_new_schema_ignores_utc_jump_but_external_does_not[sqlite] 允许一次候选试次，原 900 s 外部墙钟不变，TERM 后 5 s KILL/reap。保持原 ±1 日及 bound 三段、业务期限/断言、原 profile、禁 pytest 定时转储、golden/resource、CPU本地无设备云/真实动作。真实 B0 观察结束后独占运行；发布完整单节点 JUnit、stdout/exit、源码、计时及进程回收证据。

- memory 节点与 SQLite 独立：本候选限定 SQLite 事件仓库，已有 memory 证据没有证明其 S3 读取获益。当前 memory 长节点启动预算 0；若以后另轮证实并修复 memory 的真实可达瓶颈且满足同等离线门槛，须重新取得该单节点独立 1×900 s 授权，串行不借用 SQLite 预算。不要以同轮 SQLite 答案填补 memory。两项历史 UNKNOWN 均保留；对应新完整节点有匹配终态/JUnit 和退出，才可分别报告新 PASS 或断言 FAIL。超限/无 JUnit 继续 UNKNOWN。集成、实际运行和正式研究验收分别记录。

## 固定输入

|路径|字节|SHA256|
|---|---:|---|
| `AGENTS.md` | 1835 | `afa2f8c3211c5f294c4e9c117bc8ee76506e10087160627100bc11b2c396beec` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-archived-reader-provenance-rerun-20261202/plan.json` | 13497 | `634f0e7cb2344f1a48002ec12860f8bd81d1175225f81b4d0e66d932f9d82627` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-archived-reader-provenance-rerun-20261202/read_archived_pair.py` | 9491 | `ef99e420683f751a99bdf52e99b70d9043b02625fc6d29e6e8dc6cbf88fdc7e6` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-archived-reader-provenance-rerun-20261202/verification.public.json` | 4757 | `7a242ddcc2adb8c5390f4ab3c03aa8d6362cb4efb4e5ba712aa1f0ff3ff64551` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-archived-reader-provenance-rerun-20261202/step-report.md` | 1247 | `ea6c71f43720b407d1e6d174268ac71f5fd0aca4c7b9732e39a8f131232ae632` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-repeated-decode-readback-20261202/call-boundaries.public.json` | 2942 | `2cae9027afdd32f46d37cc4b47acad1a65cc010cc18c43b5d55273d3cac58945` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-sqlite-cold-attribution-20261202/readback.public.json` | 7604 | `ce78045d1f1b06b1f5e8e953cb024ba7facd118002acc2e064fbda2bc5aa7914` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-remaining-retests-01/closure-08/basetemp/test_local_new_schema_ignores_0/sqlite-1/runtime.db` | 22392832 | `39a2c744d36ab53ded1b354f7d86aed82c1d4ccb3a0bb6d130d3cdf6ec85157f` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-remaining-retests-01/closure-08/basetemp/test_local_new_schema_ignores_0/sqlite-1/events.db` | 27529216 | `7c0d7337c7844dea6cd293dca81fcb6789ea439327a6623e90089f005d070492` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-remaining-retests-01/closure-08/basetemp/test_local_new_schema_ignores_0/sqlite-1/events.db-wal` | 9970432 | `59fa4c71780d1473631d8ab1f08bdeb0dfa2924804f6307e5efefb88605fad45` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-remaining-retests-01/closure-08/basetemp/test_local_new_schema_ignores_0/sqlite-1/events.db-shm` | 32768 | `f69dcd7b687e77229b327141a7ddafffa41ea6b2a85c6f313313d616ba836fc2` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-memory-final-boundary-20261202/readback.public.json` | 4191 | `963bfb26474331a6ed9eec919324272b3081329717860c9ff83e4d94f7362637` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-archived-reader-summary-recovery-20261202/readback.public.json` | 4690 | `ef96245554d3a31e77eb1722028b0a3072ee14ee79ce307f7267ab06a8d6580b` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-supervision-copy-performance-20261202/copy-performance.public.json` | 10692 | `e4b44056cd183135beb6f0ad691034fa75bb659ceb75a8455c19b7edf8e348cb` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-supervision-codec-cost-20261202/codec-cost.public.json` | 6668 | `c32544619a0265dccc8e2c5fb3b51a725afce99938fe49ec8f187b3b1703c0bc` |
| `tests/test_local_temporal_decode_memo.py` | 17438 | `5f0f7b3d8c406fadef8e4b121e46e7808255ae253a1f5cf5352e7f10f018ea18` |
| `tests/test_local_temporal_copy_dispatch.py` | 8161 | `51cf42610d1b4c5c6be7594e038e0b54645368763bb38540383a6fb35a8cc437` |
| `tests/test_operational_windows.py` | 45491 | `6ff82e2e5822a62abc9c3de8b9947b215fac2d24ceb216135c7ba4a4ed552203` |
| `tests/test_operational_runtime_closure.py` | 316555 | `4faa09f6701241acd2316571595ff023a636653ccd3356f3133276efc4806440` |

## 源码

|路径|历史 SHA256|基线 SHA256|
|---|---|---|
| `src/cloud_edge_robot_arm/repositories/event_autonomy/protocol.py` | `3e4291d300398dbae41034ae728838eaf38769e65b4f6124c2423041fd3ae306` | `3e4291d300398dbae41034ae728838eaf38769e65b4f6124c2423041fd3ae306` |
| `src/cloud_edge_robot_arm/repositories/event_autonomy/sqlite.py` | `e0556227df7643293bf0fd9dc835b0477a3c38a539df7306d55a3ab09078ea0a` | `e0556227df7643293bf0fd9dc835b0477a3c38a539df7306d55a3ab09078ea0a` |
| `src/cloud_edge_robot_arm/repositories/event_autonomy/memory.py` | `149950ca17b9e1bac21a05a8f45e9d6f8f8f501ff714ca2ac7c996bb333de927` | `149950ca17b9e1bac21a05a8f45e9d6f8f8f501ff714ca2ac7c996bb333de927` |
| `src/cloud_edge_robot_arm/repositories/event_autonomy/visual_bootstrap.py` | `6285530f111e810c009b2ff2a8000872445c4deaab88a81d01ed82276621845e` | `6285530f111e810c009b2ff2a8000872445c4deaab88a81d01ed82276621845e` |
| `src/cloud_edge_robot_arm/repositories/event_autonomy/visual_supervision.py` | `1c2c2a8e2bbfa61ae196cfa2eb36e285a891e6f4420174e56d864d3cfc93d16c` | `1c2c2a8e2bbfa61ae196cfa2eb36e285a891e6f4420174e56d864d3cfc93d16c` |
| `src/cloud_edge_robot_arm/vision/local_temporal.py` | `c8a5a5a45d80a9123708125e18528b5b083c388ee389a81e44536ae84dad5f9c` | `c8a5a5a45d80a9123708125e18528b5b083c388ee389a81e44536ae84dad5f9c` |
| `src/cloud_edge_robot_arm/vision/operational_windows.py` | `1d4a55e578d35f56247439348cef31aca48b2aaf38d04968c1b45766369dda5e` | `1d4a55e578d35f56247439348cef31aca48b2aaf38d04968c1b45766369dda5e` |
| `src/cloud_edge_robot_arm/vision/worker_runtime.py` | `7c1ad5a70c65b5b20be6552dc04fbfbb4ce4aa5ecb39bf965ceb23dab98ccb3c` | `77ceeecfe3b3133c5ec36bbc3a7b60ad53b24cd35ced2cbdd8cce26b6d565c80` |
| `src/cloud_edge_robot_arm/simulation_runtime/operational_lease.py` | `caece25a750292a58a4bc6ebc585cd294d19bf8138692d0c3c792cfa0df87f54` | `caece25a750292a58a4bc6ebc585cd294d19bf8138692d0c3c792cfa0df87f54` |
