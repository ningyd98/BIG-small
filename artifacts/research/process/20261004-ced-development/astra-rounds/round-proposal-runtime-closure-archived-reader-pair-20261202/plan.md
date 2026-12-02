# 归档 SQLite 公开 reader 的两次连续读取对照

gpt-6.2-astra。当前提交 48ab8e9587b5ec6e90c64b482fd6500e21ecc02a。试次源码 d3c4919f5ba178ee6cb70e952d6806fde1a0e4f7。

## 问题及决策

- 原 SQLite 栈经 protocol.dispatch 源码第 217 行（无 private scope、实际仓库锁内）进入 _local_read_record → VisualBootstrapRecord.from_payload，处于 ground_and_route。memory 节点只证明 complete_supervision_plan 进入。两库末次提交及监督修订 3 的历史读回均已保存。此次唯一决策为：是否已有足够证据另立修复设计，研究同一真实 local 记录在独立读取之间的重复完整验证。S3 单次公开解码和被否决的 body-copy 候选均复用旧结果。

## 合法路径与执行门槛

- 本轮首选一份真实冻结 SQLite case。使用前轮完整冷副本方法，从 sqlite-1 原件复制 events.db、WAL、SHM 至新的防复用私有目录，核对字节和 SQLite 已提交视图、关联 job/task/record_key。用真实历史 SQLiteEventAutonomyRepository 的正常构造器打开一次性工作副本，保留构造器原有锁、连接和初始化。该构造器可能执行 schema 初始化，仅在工作副本允许；构造前后查询并核对目标 bootstrap、supervision 两行的完整原 JSON 字节、schema/revision 和两端已确认回执。构造造成业务记录变更、归档版本不符或记录不唯一时停止。开启 query_only 后核对有效值，再进行公开读取。

- 用 d3c4919f 历史源包、固定解释器、无活动 worker/owner/lease session 的干净进程，核实 _local_scope_for(repo) is None。通过实例公开 get_visual_bootstrap(key) 与 get_visual_supervision(key) 进入同一个装饰器；实际 _write_lock 与历史 SQLite 栈第 217 行分支相符。观察真实 _local_read_record 进入时锁已持有并在返回后释放；不替换方法、连接、锁、校验器。禁止自行构造私有 scope、注入 _local_tasks、调用私有 decoder 捷径或将历史 lease 当活动权限。没有合法公开读入口则记录不可执行并停止。内存原事件数据随进程结束；本轮不造 memory fixture，也不以 SQLite 代替该节点现场。

- G3 长扫描和其他资源密集工作自然结束或已明确错开时段才可启动。只读准入工具可复用现有资料；实施时选单个 CPU、本地离线、新独占目录。原两个 900 秒节点启动预算零。

## 一份归档中的两对读取

- 同一真实仓库、同一任务、无写入，各取一次 bootstrap 连读两次，再取 supervision 连读两次，共四次公开调用。每对之间保持同一实例和锁实现。以先前冷读的原始类型/键/输入 SHA 为基础，本轮再核对 bootstrap 与 supervision 各自的字节 SHA、修订与非空，比较每对读取前后无变化。冻结的最终 bootstrap 不一定是原 ground_and_route 瞬间的版本，不作同版本推断；supervision 也仅为 SQLite 归档的终态 S3。

- 每次调用仅在该公开 getter 的测量区间记录 CPU/wall、实际 wrapper/local reader 和领域 from_payload 进入/正常返回计数，必要时只记录 LocalEnvelope.from_payload 与 _replay_bootstrap/_replay_supervision 的聚合计数，避免逐帧落盘。可用 CPython 独立 sys.monitoring tool 的指定 code 局部 PY_START/PY_RETURN，不设置全局事件、不采参数/载荷或使用 cProfile 全量跟踪。区分最高层该类别 decoder 与嵌套 replay，尤其监督数据可能触发 bootstrap 回放；计数按每次公开调用独立归零。观察代码不改变校验结果。若已装监视工具冲突、无法区分 decoder 身份或真实锁/回退路径，则标为无效并停止。

- 验证结果类型和规范数据与已归档原文语义一致，并对每次输出作 SHA 核验，放在计时区外。第二次相同输入是缓存/复用的对照，两个类别区分成本归属。每对两次均出现完整顶层 from_payload，支持该档案公开读确有重复解码；第二次未进入则核对真实缓存来源；缺证只标未知。不要将这四次独立读取计入原节点实测调用次数或把计时代入原 900 秒。

## 预算和交付

- 最多一个有界诊断子进程、各类两次读取且无自动重试；整体冷副本与取证预算 90 秒，子进程从启动计最多 45 秒，TERM 后 2 秒 KILL 回收。若首次过慢或预算耗尽，只保存实际完成边界，不补时。采用已有验证的只读资料避免整树复制，所有日志/DB 副本仅落新目录。

- 交付四行摘要、匹配的哈希与分支、每类两次 decoder/replay 次数及时间、结束原因、对下一轮决策的影响。两类均昂贵也不能证明原 memory 节点的热点；优化前仍须独立证明身份、代际、租约/事务和篡改失效语义。本轮不改源码，不授权产品修复或真实节点重放。

## 固定输入

|路径|字节|SHA256|
|---|---:|---|
| `AGENTS.md` | 1835 | `afa2f8c3211c5f294c4e9c117bc8ee76506e10087160627100bc11b2c396beec` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-repeated-decode-readback-20261202/call-boundaries.public.json` | 2942 | `2cae9027afdd32f46d37cc4b47acad1a65cc010cc18c43b5d55273d3cac58945` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-repeated-decode-readback-20261202/step-report.md` | 1955 | `e1f53c0524f4e8c84c45497c76c85cfc4950618b762305e416d9b4c929426e7e` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-repeated-decode-readback-20261202/plan.json` | 11902 | `7e076b5a8822f8520af1344d6be17e3a4c54e4e5f907e9687f1f7aee849866e1` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-sqlite-cold-attribution-20261202/readback.public.json` | 7604 | `ce78045d1f1b06b1f5e8e953cb024ba7facd118002acc2e064fbda2bc5aa7914` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-sqlite-cold-attribution-20261202/plan.json` | 11511 | `4a4c870aa7bc1e202e93b92a12b3f1b9d749b8b8c5dc3b6c5613b0839c29265b` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-remaining-retests-01/closure-08/basetemp/test_local_new_schema_ignores_0/sqlite-1/runtime.db` | 22392832 | `39a2c744d36ab53ded1b354f7d86aed82c1d4ccb3a0bb6d130d3cdf6ec85157f` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-remaining-retests-01/closure-08/basetemp/test_local_new_schema_ignores_0/sqlite-1/events.db` | 27529216 | `7c0d7337c7844dea6cd293dca81fcb6789ea439327a6623e90089f005d070492` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-remaining-retests-01/closure-08/basetemp/test_local_new_schema_ignores_0/sqlite-1/events.db-wal` | 9970432 | `59fa4c71780d1473631d8ab1f08bdeb0dfa2924804f6307e5efefb88605fad45` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-remaining-retests-01/closure-08/basetemp/test_local_new_schema_ignores_0/sqlite-1/events.db-shm` | 32768 | `f69dcd7b687e77229b327141a7ddafffa41ea6b2a85c6f313313d616ba836fc2` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-memory-final-boundary-20261202/readback.public.json` | 4191 | `963bfb26474331a6ed9eec919324272b3081329717860c9ff83e4d94f7362637` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-supervision-codec-cost-20261202/codec-cost.public.json` | 6668 | `c32544619a0265dccc8e2c5fb3b51a725afce99938fe49ec8f187b3b1703c0bc` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-supervision-copy-performance-20261202/copy-performance.public.json` | 10692 | `e4b44056cd183135beb6f0ad691034fa75bb659ceb75a8455c19b7edf8e348cb` |

## 源码

|路径|历史 SHA256|当前 SHA256|
|---|---|---|
| `tests/test_operational_runtime_closure.py` | `4faa09f6701241acd2316571595ff023a636653ccd3356f3133276efc4806440` | `4faa09f6701241acd2316571595ff023a636653ccd3356f3133276efc4806440` |
| `src/cloud_edge_robot_arm/repositories/event_autonomy/protocol.py` | `3e4291d300398dbae41034ae728838eaf38769e65b4f6124c2423041fd3ae306` | `3e4291d300398dbae41034ae728838eaf38769e65b4f6124c2423041fd3ae306` |
| `src/cloud_edge_robot_arm/repositories/event_autonomy/sqlite.py` | `e0556227df7643293bf0fd9dc835b0477a3c38a539df7306d55a3ab09078ea0a` | `e0556227df7643293bf0fd9dc835b0477a3c38a539df7306d55a3ab09078ea0a` |
| `src/cloud_edge_robot_arm/repositories/event_autonomy/visual_bootstrap.py` | `6285530f111e810c009b2ff2a8000872445c4deaab88a81d01ed82276621845e` | `6285530f111e810c009b2ff2a8000872445c4deaab88a81d01ed82276621845e` |
| `src/cloud_edge_robot_arm/repositories/event_autonomy/visual_supervision.py` | `1c2c2a8e2bbfa61ae196cfa2eb36e285a891e6f4420174e56d864d3cfc93d16c` | `1c2c2a8e2bbfa61ae196cfa2eb36e285a891e6f4420174e56d864d3cfc93d16c` |
| `src/cloud_edge_robot_arm/vision/worker_runtime.py` | `7c1ad5a70c65b5b20be6552dc04fbfbb4ce4aa5ecb39bf965ceb23dab98ccb3c` | `77ceeecfe3b3133c5ec36bbc3a7b60ad53b24cd35ced2cbdd8cce26b6d565c80` |
| `src/cloud_edge_robot_arm/vision/local_temporal.py` | `c8a5a5a45d80a9123708125e18528b5b083c388ee389a81e44536ae84dad5f9c` | `c8a5a5a45d80a9123708125e18528b5b083c388ee389a81e44536ae84dad5f9c` |
