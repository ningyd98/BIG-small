# 内存 UTC 完整节点的独立准入计划

gpt-6.2-astra。基线 f577745ed035f2282e68e15b83d176c212dfcae8，原试次 d3c4919f5ba178ee6cb70e952d6806fde1a0e4f7。

## 原节点真值与证据边界

- memory 首次 -11，之后两次关闭定时转储达到 900 s。最后独立试次仅出现 memory-1，其真实监督收尾方法在插件时钟 822.505 s 进入，未见正常返回，外层 900.016 s TERM、无 JUnit；末次 job 发布为 rowid 13、监督修订 3 的 RESERVE_PLAN。最后两个离散样本支持主线程在运行，五个原观测点不包含 _copy 或 getter，不能定位到具体复制函数。SQLite 两类 getter 短时聚合 CPU 比 0.846900766，只作候选来源与门槛设计的旁证。

- 静态路径：真实测试将工厂的 SQLite events repository 关闭后换成 InMemoryEventAutonomyRepository。scope 外的 local reader 在该实例真实 _lock 内，经 local_get_unlocked 读取 _local_tasks 中序列化记录，命中时由 domain.from_payload 进入 LocalEnvelope，最终 _copy。memory-1/runtime.db 保存 job 事务的 complete_updates，可以取出本次提交的完整 value；保留下来的 events.db 属于已关闭的工厂初始仓库。内存字典生命周期随进程结束。当前未找到合法的历史归档导入入口；local_put_unlocked 明确要求注册的私有 scope。直接给 _local_tasks 赋值、伪造 scope、复用旧 owner 或把 job 库换名均不能提供原锁读回证据。

## 当前准入与最短独立诊断

- SQLite 900 s 候选试次优先，必须等它自然终止、核对终态及进程组清退，并与真实 B0、G3 等重作业错峰。本轮计划阶段仅固定输入、审阅源码。主节点当前预算为零。先一次静态查找既有测试/归档是否已保留同时绑定该 memory 试次、同一 category、原 revision/内容摘要、真实实例 lock 和进入 domain/_copy 的回执，或有生产支持的安全恢复入口。核对 R175 记录的用途，资源清理回执本身不算 reader 内容。查找限单进程 45 s，发现可复用真证据则引用原件和 SHA，不再重复相同测量。

- 没有合法仓库恢复时，只授权可选的独立纯解码诊断。复制本次 memory-1 完整已关闭 runtime.db/存在的 sidecars 到新私有目录、逐文件核对 SHA，验证已有 13 条 COMPLETE、目标 job/attempt 和语义。仅从 job 侧 complete_updates 中取 rowid 13 的 supervision.value 及最后持久 bootstrap.value（明确各自 rowid、修订和未必是同一时刻），记录父载荷字节 SHA、派生规范 UTF-8 SHA、长度、租约/来源绑定。拒绝缺项、多候选、记录不完整或试次错配。不把派生 JSON 字节称为在已消失的内存仓库中直接获取的 raw。

- 以原试次完整历史源映射、固定解释器和同一业务字段，用冻结的精确 str 候选文件替换隔离比较树中的唯一 codec 文件，验证与相应基线的唯一差异及全部关键导入路径。对两种 memory 来源的值，以真实公开 VisualBootstrapRecord.from_payload / VisualSupervisionRecord.from_payload 串行测量。外部薄探针另行只验证精确 str 值到达 _copy 及额外 isinstance 在候选为 0；基线与候选输出、修订、来源、lease、历史摘要及篡改拒绝完全一致。三组 AB/BA/AB，单子进程 30 s、总 180 s，禁网/付费/设备、无作业执行。预注册每类 CPU 中位比≤1.02、聚合≤0.95、至少两组改善、wall 中位比≤1.05。若条件不成立就记录反证并停。即使全部满足，也仅证明 memory 来源载荷的纯解码收益，不能单独批准原 memory 900 s。

## 真实 reader 门槛与条件预算

- 若确有合法 fixture 或已保存现场读回，逐项证明确切原内容、同一类别、真实 InMemoryEventAutonomyRepository、真实装饰器和 _lock、无冒用 private scope、无实际 live authority，并证明该类数据通过 domain codec 和 _copy。归档导入若只能通过业务写流程，则必须使用现成受支持 fixture 的正常入口并核对完整来源；不得绕过 guard 重建测试状态。现有资料未证明该入口，当前不授权新建启动完整软件 worker 的 fixture。如新证据需要扩大范围，须另立 Astra 计划。

- 仅在上述真实 reader 证据可取且源归属与原试次一致、短时真实 memory reader 的三个 AB/BA/AB 对照达到同一门槛并通过输出/计数/严格负控后，可使用独立一次完整 memory 节点预算。既有可比真实短时结果优先复用；如确有现成合法 fixture，最多六个串行子进程、每个≤45 s、总≤240 s，先证明真实读取条件再开始计时。若只有静态可达或纯 codec 数据，显式记录不准入，留待新的合法诊断，不能以 SQLite 成绩抵扣。

- 获准后唯一 nodeid 为 tests/test_operational_runtime_closure.py::test_local_new_schema_ignores_utc_jump_but_external_does_not[memory]，单次原 900 s 墙钟、TERM 后 5 s KILL/reap，绝不与 SQLite 或 B0 同跑。保留原 ±1 日及独立 bound、业务 TTL、原 fixture/profile、faulthandler_timeout=0、全量前置和输入核验。在新目录保存原始 stdout、JUnit、退出、超限、子进程清理和阶段证据。只有有效完整节点终态与 JUnit、退出一致才可新报 PASS/断言 FAIL；超限、缺 JUnit 或提前终止仍为 UNKNOWN。首次及历次原始记录、分母与研究边界保留。

## 固定输入

|路径|字节|SHA256|
|---|---:|---|
| `AGENTS.md` | 1835 | `afa2f8c3211c5f294c4e9c117bc8ee76506e10087160627100bc11b2c396beec` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-memory-final-boundary-20261202/readback.public.json` | 4191 | `963bfb26474331a6ed9eec919324272b3081329717860c9ff83e4d94f7362637` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-memory-final-boundary-20261202/read_final_boundary.py` | 5612 | `cd71ee5ecd1af8b6590fb30666b773e4ca5bf734b2591a38fd1cefb6a738d2bb` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-memory-final-boundary-20261202/plan.json` | 13266 | `da64877578c3d9dc925944ce101b9fa09ebfa3ef6ea9f3703234f512d201ed45` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-exact-string-output-path-20261202/archived-short-trials.public.json` | 34520 | `072907a41be2ee083c6ed45bb94b7fa7809e183b99807dd79ffa0b9e13ae74bc` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-exact-string-output-path-20261202/plan.json` | 10097 | `702a088e763329f116e5630f310ada375d5d381b3e95080e7bb1b0ba365260b2` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-durable-reader-purity-review-20261202/codec-shape.public.json` | 1470 | `172bcf61f72908df57924839773f429d1df4df4e41b8d19d425fd56de77c2a78` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-durable-reader-purity-review-20261202/measure_builtin_strings.py` | 4633 | `4d4aa5187032a66d15da1f0754a74e371e77a512d48dba3f0bd96c68840f2916` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-memory-supervision-observation-01/code-observations.tsv` | 444 | `28b1075ab0509756226947456eb0f2ae5a5348b43243b44cdc3802f98cbd7839` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-memory-supervision-observation-01/thread-samples.jsonl` | 59085 | `fe46bd1b777ba9b731e0d2abd7a4ef1bcbfb50104e8def400f213616140aecdf` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-memory-supervision-observation-01/verification.json` | 582 | `59c2d402a6357f82008d02934cf940e4f0c4f4141ad2f985c9b36e19f0ddb7bc` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-memory-supervision-observation-01/basetemp/test_local_new_schema_ignores_0/memory-1/runtime.db` | 22323200 | `2a8b6836d84de66df145b5ec60947c45db6a5abcdfd756e3372a843bdd8e0b9a` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-memory-supervision-observation-01/basetemp/test_local_new_schema_ignores_0/memory-1/events.db` | 327680 | `851199f0503d55c003d9fc1b638846e4a9e4b43474aaf4c95fb5bb453af506a8` |
| `cache/research/proposal-all-tests-sol62-20261130/pytest-resume-02/closure-07/pytest.txt` | 1536 | `f0176093e357ef8142caece17c43766c2baf41da70712f924ac76ffa1c8d59a9` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-remaining-retests-01/closure-07/verification.json` | 417 | `0f9f789506fc850ddb3465e37b5abd3f1a96f6dcb7ced6e74237f9403f0cfbf0` |
| `cache/research/proposal-all-tests-sol62-20261130/utc-exact-string-01/base-manifest.json` | 53464 | `a22890420389f16baf13f5d092b9c41ce9ae8b861b9cd0f200007984216191f5` |
| `cache/research/proposal-all-tests-sol62-20261130/utc-exact-string-01/trial-manifest.json` | 53464 | `2296e6ef9122ddf0fa4db48e44f459b748e0182dcc204c8aebed97bd14b95524` |
| `cache/research/proposal-all-tests-sol62-20261130/utc-exact-string-01/base/src/cloud_edge_robot_arm/vision/local_temporal.py` | 121341 | `c8a5a5a45d80a9123708125e18528b5b083c388ee389a81e44536ae84dad5f9c` |
| `cache/research/proposal-all-tests-sol62-20261130/utc-exact-string-01/trial/src/cloud_edge_robot_arm/vision/local_temporal.py` | 121389 | `81a5cb3e581da21d8ed460cdac186e2e4c05da334fba539961d33ce515aca867` |

## 源码

|路径|试次 SHA256|当前 SHA256|
|---|---|---|
| `tests/test_operational_runtime_closure.py` | `4faa09f6701241acd2316571595ff023a636653ccd3356f3133276efc4806440` | `4faa09f6701241acd2316571595ff023a636653ccd3356f3133276efc4806440` |
| `tests/test_visual_worker_factory.py` | `5f99a6bf6e9850875423a5a9eca5f47bbe88e4ff12b97048f218de19b76c57f9` | `5f99a6bf6e9850875423a5a9eca5f47bbe88e4ff12b97048f218de19b76c57f9` |
| `src/cloud_edge_robot_arm/repositories/event_autonomy/memory.py` | `149950ca17b9e1bac21a05a8f45e9d6f8f8f501ff714ca2ac7c996bb333de927` | `149950ca17b9e1bac21a05a8f45e9d6f8f8f501ff714ca2ac7c996bb333de927` |
| `src/cloud_edge_robot_arm/repositories/event_autonomy/protocol.py` | `3e4291d300398dbae41034ae728838eaf38769e65b4f6124c2423041fd3ae306` | `3e4291d300398dbae41034ae728838eaf38769e65b4f6124c2423041fd3ae306` |
| `src/cloud_edge_robot_arm/repositories/event_autonomy/visual_bootstrap.py` | `6285530f111e810c009b2ff2a8000872445c4deaab88a81d01ed82276621845e` | `6285530f111e810c009b2ff2a8000872445c4deaab88a81d01ed82276621845e` |
| `src/cloud_edge_robot_arm/repositories/event_autonomy/visual_supervision.py` | `1c2c2a8e2bbfa61ae196cfa2eb36e285a891e6f4420174e56d864d3cfc93d16c` | `1c2c2a8e2bbfa61ae196cfa2eb36e285a891e6f4420174e56d864d3cfc93d16c` |
| `src/cloud_edge_robot_arm/vision/worker_runtime.py` | `7c1ad5a70c65b5b20be6552dc04fbfbb4ce4aa5ecb39bf965ceb23dab98ccb3c` | `77ceeecfe3b3133c5ec36bbc3a7b60ad53b24cd35ced2cbdd8cce26b6d565c80` |
| `src/cloud_edge_robot_arm/vision/local_temporal.py` | `c8a5a5a45d80a9123708125e18528b5b083c388ee389a81e44536ae84dad5f9c` | `c8a5a5a45d80a9123708125e18528b5b083c388ee389a81e44536ae84dad5f9c` |
