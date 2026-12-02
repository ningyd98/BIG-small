# SQLite 精确字符串候选原节点的终态冷读计划

gpt-6.2-astra。计划提交 0f1eb5ed1ee711dc23c7cab7220882fffb6add43。

## 已核对终态

- 候选源码完整节点仅出现 sqlite-1，900.025 秒外部 SIGTERM，exit -15、无 JUnit、两项进程组清理列表为空；结果 UNKNOWN_EXTERNAL_TIMEOUT。原 900.016 秒与第二次 900.023 秒的超限记录各自保留。此前四读取的聚合 CPU 比 0.846900766 衡量归档 getter 短时成本，不能判定此次三段进度或实际耗时归因。

- 本轮计划阶段仅核对监督输出、源配置、哈希与文件元数据。新试次 events.db 33939456 字节、WAL 12421832、SHM 32768、runtime.db 28319744；大小增加不是提交次数、阶段或最后 operation 的直接证据。旧第二次试次冷读得到 13 条共同提交、监督修订 3 的 RESERVE_PLAN；新试次最后提交暂记未知。

## 取证准入和前置

- B0 软件测试优先。仅在无 CPU/I/O 竞争时，对已退出进程且无写入者的材料执行一次本地只读比较。目录固定为本次 original-sqlite-single 下实际 sqlite-1，排除 pytest 别名目录重复计算。复核 admission.json、trial-manifest、启动脚本 PYTHONPATH 与 pytest pythonpath、固定候选 local_temporal.py、原 test 文件；区分启动前哈希/配置和原进程已导入模块证据。计划 HEAD 与试次源码来源分别记录。

- 复核表中源文件 SHA，确认相关 DB/WAL/SHM/journal 集合稳定；按原名完整复制至新的独占私有目录并复核 SHA。只在冷工作副本以 mode=ro/query_only 读，各自 quick_check 并保留 WAL 感知；见缺文件、变化或不完整 WAL 则停止，不对单独主文件强行归因。既有旧库读回报告优先复用，无需再次扫描旧库。

## 最小比较与停止条件

- 复用固定 read_cold_sqlite.py 的 SQL/语义字段，输入根和摘要预期单独配置。禁止直接沿用针对“恰好 13 条”“最后 RESERVE_PLAN”的历史断言；13 仅为对照值。先读取各库 job/attempt、job event、最终确认、各 publication phase、operation id/SHA、row_revision、event/job receipt，再读最后相关监督行的 category、revision、history 末 transition。行多时按条件选取，最大载荷不输出，保持完整 local/schema 原序列。两库以本次共同 operation id/hash 与回执核对，若数量/phase 不同则分别报告最后已共同证明和单边待证边界。

- 跨试次使用相同 job 阶段、动作名、category、监督 revision、commit phase 作规范语义前缀对比；每次生成的不同随机 ID、归档时间或绝对哈希不能直接作为跨次相等条件。若新库有 COMPLETE_PLAN 或后续状态，报告最后确认的转换、相对旧边界提前/越过以及是否留下下一 scope；若仍在 RESERVE_PLAN 则仅说明最后已持久的共同边界。若有 pending/partial 或旧状态的合法分支，明示而不补造正常返回。单次跨试次区别不能单独归因于 exact-str 优化。

- 关联进程及线程采样的时间起点、CPU 增量、状态和目录，不把旧 scope 的锁旁路当作本次实测；确认新监视路径是否覆盖真实 DB，若未覆盖将锁状态列为未知。判断可证的工作进展或停留区间；运行态、文件增长、零排队快照也不能证明 Python 热点/死锁、方法完成/断言通过。只有下次待证假设，不能据此直接修复。

## 预算与交付

- 仅一次串行冷读，外部 120 秒累计限额。新、旧 SQLite 或 memory 原节点、getter/codec benchmark 和产品修改预算均为零。若预算到期停止并保留未证项。输出独立小型派生 JSON 和步骤报告，包含 SQL、输入/副本 SHA、候选及旧边界对照、最新完整确认与未证分支、外层退出、分母和剩余证据缺口。旧证据、业务时限、±1 日及最终 hard-bound 场景不变。

## 固定输入

|路径|字节|SHA256|
|---|---:|---|
| `AGENTS.md` | 1835 | `afa2f8c3211c5f294c4e9c117bc8ee76506e10087160627100bc11b2c396beec` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-exact-string-output-path-20261202/plan.json` | 10097 | `702a088e763329f116e5630f310ada375d5d381b3e95080e7bb1b0ba365260b2` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-exact-string-output-path-20261202/run_original_sqlite.py` | 3969 | `b14e5f29ee8008a5b3d61245a05b8fb0b9bee3a17cbd3192d5ec85dc68cfbc73` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-exact-string-output-path-20261202/archived-short-trials.public.json` | 34520 | `072907a41be2ee083c6ed45bb94b7fa7809e183b99807dd79ffa0b9e13ae74bc` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-sqlite-cold-attribution-20261202/readback.public.json` | 7604 | `ce78045d1f1b06b1f5e8e953cb024ba7facd118002acc2e064fbda2bc5aa7914` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-sqlite-cold-attribution-20261202/read_cold_sqlite.py` | 6161 | `5f2a76822871a3c1b9361a6189d4f3ca982ae098ca5935d46c4137eeccab21b6` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-sqlite-cold-attribution-20261202/plan.json` | 11511 | `4a4c870aa7bc1e202e93b92a12b3f1b9d749b8b8c5dc3b6c5613b0839c29265b` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-sqlite-cold-attribution-20261202/step-report.md` | 960 | `919a762ef43b35f3e6d20f4b5f6c7740d0c747efa6a6a132e6b1ebc8bbae088f` |
| `cache/research/proposal-all-tests-sol62-20261130/utc-exact-string-01/trial-manifest.json` | 53464 | `2296e6ef9122ddf0fa4db48e44f459b748e0182dcc204c8aebed97bd14b95524` |
| `cache/research/proposal-all-tests-sol62-20261130/utc-exact-string-01/base-manifest.json` | 53464 | `a22890420389f16baf13f5d092b9c41ce9ae8b861b9cd0f200007984216191f5` |
| `tests/test_operational_runtime_closure.py` | 316555 | `4faa09f6701241acd2316571595ff023a636653ccd3356f3133276efc4806440` |
| `cache/research/proposal-all-tests-sol62-20261130/pytest-resume-02/closure-08/audit.json` | 581 | `7645eb2c7580adc9d44333213892940e8b22851dec73493e2d30ef6cf39d7b41` |
| `cache/research/proposal-all-tests-sol62-20261130/pytest-resume-02/closure-08/pytest.txt` | 10499 | `cc06a81cf0e13f3fb3210a18b873b8ff8bfc6f4651bf7bdae0dbcc1802d7841c` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-remaining-retests-01/closure-08/verification.json` | 417 | `ad9173a871f6de83fafd38aaa7715009ceb5a76afe7909ec3589b57a976e1af2` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-remaining-retests-01/closure-08.sqlite-metadata-supplement-01.jsonl` | 26502 | `8e4c4e115d7d909dac540906ac48eb4fb7356e45d017446f7e838d5cfa5fbe60` |
| `cache/research/proposal-all-tests-sol62-20261130/utc-exact-string-01/original-sqlite-single/admission.json` | 590 | `9b3c3e921ada4e8133c3f7aaa8e86f9ca9e3f6cc83fd4c19b6239f74a3e49ed5` |
| `cache/research/proposal-all-tests-sol62-20261130/utc-exact-string-01/original-sqlite-single/launch-intent.json` | 3133 | `d68744c40c1f44fe3b47371656c4497aea70031c25a0d3a6f71f74aae6282788` |
| `cache/research/proposal-all-tests-sol62-20261130/utc-exact-string-01/original-sqlite-single/process.json` | 30 | `c480a298c413e878cc56ee04352c749f3456120730295c793c793bedbeff0f12` |
| `cache/research/proposal-all-tests-sol62-20261130/utc-exact-string-01/original-sqlite-single/pytest.txt` | 438 | `480299f9191f3a01d1f47d1001ee428beb0a04562eae73d9c04a0d942dbce885` |
| `cache/research/proposal-all-tests-sol62-20261130/utc-exact-string-01/original-sqlite-single/supervisor-samples.jsonl` | 5169 | `687b5f41a1e95fba001bae74b587348e72ca2e842ca1adb876672385cd246402` |
| `cache/research/proposal-all-tests-sol62-20261130/utc-exact-string-01/original-sqlite-single/thread-samples.jsonl` | 53433 | `141cca9ed9d0b2ff6d08664ae79cd87670249878c53a32866f0d0e0c8ae972d1` |
| `cache/research/proposal-all-tests-sol62-20261130/utc-exact-string-01/original-sqlite-single/thread-sampling-preflight.json` | 112 | `740aa1da014bffde1555689174d45479df97aa6e1afe81e4ce9e7dd9c6801c45` |
| `cache/research/proposal-all-tests-sol62-20261130/utc-exact-string-01/original-sqlite-single/verification.json` | 418 | `fca70421379ce3e4883e120f78e170bf52b42c6aa075ae61acc7a8ab7cd46e50` |
| `cache/research/proposal-all-tests-sol62-20261130/utc-exact-string-01/original-sqlite-single/basetemp/test_local_new_schema_ignores_0/sqlite-1/events.db` | 33939456 | `81d82c1b2a564150bb9a84d5db97d0324338d5e6da405a3fe39efc9dfa886a59` |
| `cache/research/proposal-all-tests-sol62-20261130/utc-exact-string-01/original-sqlite-single/basetemp/test_local_new_schema_ignores_0/sqlite-1/events.db-wal` | 12421832 | `b3a2e3a9b48ffa258ad5f3d473688202b54cb6fb72d226956da9cb494f6248ae` |
| `cache/research/proposal-all-tests-sol62-20261130/utc-exact-string-01/original-sqlite-single/basetemp/test_local_new_schema_ignores_0/sqlite-1/events.db-shm` | 32768 | `b0db7cdc2f2ab8ec710ab913c9376d47c283c1c03095c62a726d8581ef2fc4a6` |
| `cache/research/proposal-all-tests-sol62-20261130/utc-exact-string-01/original-sqlite-single/basetemp/test_local_new_schema_ignores_0/sqlite-1/runtime.db` | 28319744 | `730206137d7c9a074bca2255e0680f214619264cb3b655608a04e152ada06db6` |
| `cache/research/proposal-all-tests-sol62-20261130/utc-exact-string-01/trial/src/cloud_edge_robot_arm/vision/local_temporal.py` | 121389 | `81a5cb3e581da21d8ed460cdac186e2e4c05da334fba539961d33ce515aca867` |
| `cache/research/proposal-all-tests-sol62-20261130/utc-exact-string-01/trial/src/cloud_edge_robot_arm/vision/worker_runtime.py` | 155978 | `77ceeecfe3b3133c5ec36bbc3a7b60ad53b24cd35ced2cbdd8cce26b6d565c80` |
| `cache/research/proposal-all-tests-sol62-20261130/utc-exact-string-01/trial/src/cloud_edge_robot_arm/repositories/event_autonomy/protocol.py` | 28443 | `3e4291d300398dbae41034ae728838eaf38769e65b4f6124c2423041fd3ae306` |
| `cache/research/proposal-all-tests-sol62-20261130/utc-exact-string-01/trial/src/cloud_edge_robot_arm/repositories/event_autonomy/sqlite.py` | 151515 | `13f152693246afd4533b0eceb83d7d3f1070341538a93ee191b66d1eca46e8a2` |
| `cache/research/proposal-all-tests-sol62-20261130/utc-exact-string-01/trial/src/cloud_edge_robot_arm/simulation_runtime/sqlite_repository.py` | 138430 | `6e1ae6471e5d75c195057e1f8e1f90854b1efcfe21f21660bd0a7d75a6d21eb2` |
