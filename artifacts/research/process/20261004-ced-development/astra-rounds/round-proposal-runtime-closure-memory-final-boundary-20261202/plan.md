# memory UTC 最后观测边界的冷读归因计划

gpt-6.2-astra；仅计划。HEAD d3c4919f5ba178ee6cb70e952d6806fde1a0e4f7。宿主 SC_CLK_TCK 为 100。

## 已知终态与定位

- 五个 code object 均有 ARMED 回执。TID 4 的 ground_and_route 在插件相对时钟 3.771 秒进入、235.607 秒正常返回，故执行约 231.837 秒。随后 _b_t3_supervision 进入，约 586.898 秒后（822.505 秒）进入 complete_supervision_plan，之后未见正常 RETURN。外层 900.016 秒 SIGTERM，无 JUnit、无遗留。两个计时原点不同，禁止直接相减声称精确方法耗时。甚至在该方法进入前，已耗去大部分试次预算，不能把全部 900 秒归给它。

- 同一 TID 4 在外层约 840.059 和 870.061 秒均采样为 R、wchan=0，其 user ticks 增 1166、kernel ticks 增 1829。以宿主 SC_CLK_TCK 和实际时间轴对齐后计算 CPU，分别报告两类；有运行态及持续消耗与整段一直被动阻塞不符，不能断言纯 Python 计算、锁竞争、系统调用或具体函数是热点。发生未监视的异常展开时不会生成 PY_RETURN，故最后可证执行边界为进入该方法，不能保证直到终止仍驻留其中。

## 仅用现有证据的核对顺序

- B0 优先。当前仅授权低优先级离线查证和小型派生报告，不启动节点、诊断重放、模拟器、云端或设备；如会竞争 B0 的 CPU/IO，则延后。临时目录、历史失败与表中原始字节保持原样。

- 核对所有输入 SHA、启动记录、唯一 nodeid、实际监视源码、五点序号和线程 ID。以原始 JSONL 解析 TID 4 与主要辅助线程的累积 ticks/状态，去除路径符号链接别名导致的 DB 重复统计。核对监督进程、线程采样与插件三个时间起点；可证对齐给出误差界，不能完全对齐则保留各自时标和近似性。不从两个离散样本推断没有瞬时锁等待。

- 仅从本轮已关闭的 memory-1/runtime.db 和 events.db 建立新的冷副本并按大小/sha 复核；若出现 WAL/SHM/journal，先锁定对应完整冷文件集，不把 DB 主文件单独当最终视图。用 query_only、mode=ro 查 job/attempt、最终确认、各 publication 的 rowid/phase/semantic transition 标签，从已提交数据证明最新监督修订及是否出现 COMPLETE_PLAN。先对本轮独立取证，再与上轮 13 条/RESERVE_PLAN 对照，不能从相同文件大小或前轮结果直接移植结论。此模式事件仓库在进程内存，不能从 factory 保留的 events.db 反推内存状态。只输出标签、长度、摘要和 SQL；原库不外发。

## 源代码边界及可证伪分支

- 由真实方法顺序标注：外层 RLock → assert_supervision_plan_pending（同线程可重入、两次 current-source 检查，检查句柄、帧和 ledger）→ 删除本地 handle → _operational_finish → _supervision_transition 的本地 COMPLETE_PLAN 分支 → 正常 return，或拒绝时执行到期分类并抛出。逐个标注可持久/仅内存状态，检查已提交 operation/receipt 和最终确认。PY_START 发生于方法体，不能证实已获得锁；同一 RLock 的同线程重入不构成自死锁证据。

- 若最新冷库存在完整 COMPLETE_PLAN，则至少已到该持久化边界，审查提交后返回、异常处理与后续代码；反之只说明未观察到该项持久提交，检查、关窗、转换中的同步开销与瞬时锁争用仍待区分。文件尺寸或 R 状态不能判定分支。SQLite UTC/早轮 memory 的归因分别保留。

- 可证伪的最小独立后续检查仅作候选：若现存完整冷数据能还原原 codec 的纯输入，可另立 Astra 计划，在独立短预算下单次度量该指定输入一次只读解码，检查真实尺寸是否产生可测的 CPU 放大；不能从单次 codec 代价证明原方法热点。若需区分三个方法体子阶段或异常展开，也须另行授权与计划。本轮真实/合成测试及 900 s 节点重跑预算均为零。

## 验收

- 交付只读步骤报告，区分已见方法入口、已确认持久状态、主线程 CPU 证据和未观测分支；保留 UNKNOWN_EXTERNAL_TIMEOUT 和原始 SIGSEGV，各占对应历史记录，不改分母。不满足冷读一致性时明确未证，不能越过证据边界归责。无产品/测试改动、真实运行或正式研究验收。

## 固定输入

|路径|字节|SHA256|
|---|---:|---|
| `AGENTS.md` | 1835 | `afa2f8c3211c5f294c4e9c117bc8ee76506e10087160627100bc11b2c396beec` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-supervision-observation-20261202/plan.json` | 33523 | `84c18b34d78ff6d3975092a4f226b6c53dd99743684ce8be21117e01f2b03a28` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-supervision-observation-20261202/plan.md` | 27946 | `0edb14fad186ecfcd9d8bb661d2b287fce9afd92a442368920f956759b772f6f` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-supervision-observation-20261202/closure_local_monitor.py` | 7607 | `60e79aec9cdb51fc73f0f3cb6becc03b1c178a611418c0f2d6bc946d5064f753` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-supervision-observation-20261202/run_diagnostic.py` | 6439 | `5215deeeb34b9b40dd8c5766d12a410011ab2f2656aca48478094498e2ef7686` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-supervision-observation-20261202/compatibility.public.json` | 398 | `031ced58c5d8a022debc9bde7d86dfd02b7e8812fe80ad39f5dfdb4122172e5f` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-supervision-observation-20261202/step-report.md` | 698 | `ac078f4fdf3c63b46ec94450843aa3d951e22c76950c5cdbd6777f25bfad85d9` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-utc-memory-cpu-20261202/closed-db.public.json` | 2862 | `c155f189f37b092b8c7e5496f7fb98277e82523e9432b2beb18741df15daa345` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-utc-memory-cpu-20261202/read_publications.py` | 2978 | `442d14ae6b67b6ab2713244c94963559da400cdd89265fea6eb7352fc9747c8f` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-utc-memory-cpu-20261202/step-report.md` | 1072 | `60733b187385f9e66f20dea3af27a7e1ce7af1217f4a4121df300e6b531ffbc9` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-memory-supervision-observation-01/code-observations.tsv` | 444 | `28b1075ab0509756226947456eb0f2ae5a5348b43243b44cdc3802f98cbd7839` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-memory-supervision-observation-01/compatibility.tsv` | 339 | `088617e076eec328d75848c8ec226075b07e14895f9ae40fb1c80ae7e5ac6d04` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-memory-supervision-observation-01/launch-intent.json` | 2777 | `63793f795205c1e7ccce761dc4f53eedf5e4f498501d483fe9b164dac35644ce` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-memory-supervision-observation-01/launch-lock.json` | 71 | `f9ed7353d28ca6812a52401f218f7789edceef58c8fd5e3478603c2ccb1de22c` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-memory-supervision-observation-01/process.json` | 28 | `42fac6f6d3e8b838780ea4114ab1a4d1d8b7898131be8047b91ee4c261f18049` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-memory-supervision-observation-01/pytest.txt` | 438 | `a180bf3654bf33a6a0ee93fa4982f99ba84f555f36b34b0e38367422297f62ff` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-memory-supervision-observation-01/supervisor-samples.jsonl` | 5112 | `cb6cf7a890ba4c3e64c8a609787b1ab4e4ddbe3ef6ade86cddebb2e4736525fe` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-memory-supervision-observation-01/thread-samples.jsonl` | 59085 | `fe46bd1b777ba9b731e0d2abd7a4ef1bcbfb50104e8def400f213616140aecdf` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-memory-supervision-observation-01/verification.json` | 582 | `59c2d402a6357f82008d02934cf940e4f0c4f4141ad2f985c9b36e19f0ddb7bc` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-memory-supervision-observation-01/basetemp/test_local_new_schema_ignores_0/memory-1/events.db` | 327680 | `851199f0503d55c003d9fc1b638846e4a9e4b43474aaf4c95fb5bb453af506a8` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-memory-supervision-observation-01/basetemp/test_local_new_schema_ignores_0/memory-1/runtime.db` | 22323200 | `2a8b6836d84de66df145b5ec60947c45db6a5abcdfd756e3372a843bdd8e0b9a` |
| `tests/test_operational_runtime_closure.py` | 316555 | `4faa09f6701241acd2316571595ff023a636653ccd3356f3133276efc4806440` |
| `tests/test_visual_worker_factory.py` | 15847 | `5f99a6bf6e9850875423a5a9eca5f47bbe88e4ff12b97048f218de19b76c57f9` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-memory-supervision-observation-01/basetemp/test_local_new_schema_ignores_0/memory-1/source/src/cloud_edge_robot_arm/vision/worker_runtime.py` | 155168 | `7c1ad5a70c65b5b20be6552dc04fbfbb4ce4aa5ecb39bf965ceb23dab98ccb3c` |
| `src/cloud_edge_robot_arm/vision/local_temporal.py` | 121341 | `c8a5a5a45d80a9123708125e18528b5b083c388ee389a81e44536ae84dad5f9c` |
| `src/cloud_edge_robot_arm/vision/operational_windows.py` | 51050 | `1d4a55e578d35f56247439348cef31aca48b2aaf38d04968c1b45766369dda5e` |
| `src/cloud_edge_robot_arm/repositories/event_autonomy/memory.py` | 90987 | `149950ca17b9e1bac21a05a8f45e9d6f8f8f501ff714ca2ac7c996bb333de927` |
| `src/cloud_edge_robot_arm/simulation_runtime/sqlite_repository.py` | 138430 | `6e1ae6471e5d75c195057e1f8e1f90854b1efcfe21f21660bd0a7d75a6d21eb2` |

## 试次源码归属

试次快照与 git show d3c4919f5ba178ee6cb70e952d6806fde1a0e4f7:src/cloud_edge_robot_arm/vision/worker_runtime.py 的 155168 字节逐字节相等，SHA256 均为 7c1ad5a70c65b5b20be6552dc04fbfbb4ce4aa5ecb39bf965ceb23dab98ccb3c。调用图和行号仅据这两份相同历史字节核对。原计划误列当时的工作树候选 SHA256 c19ebf6889538f281d65d201929b5bbeaf6238b0e0eb1d415c27491e7697a948（155934 字节）；此次复核工作树候选 SHA256 为 77ceeecfe3b3133c5ec36bbc3a7b60ad53b24cd35ced2cbdd8cce26b6d565c80（155978 字节）。工作树 check_active 的变动仅留作漂移记录，不参与诊断输入或调用图判断。
