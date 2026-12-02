# UTC 两个未终结节点的提交后边界与真实内存读取判别

gpt-6.2-astra。基线 807b2650d6e9053fbddbda0d104957d650a7afe3。

## 问题与可证边界

- SQLite 原 900.025 s 候选两库共同提交第 14 项监督 COMPLETE_PLAN 修订4，旧试次共同提交13项止于 RESERVE_PLAN 修订3。均仅 sqlite-1、未确认终态。第14次提交发生在 _local_commit 内。其后仍须 BEGIN IMMEDIATE、返回 final_updates，_local_mutate 中 VisualSupervisionRecord.from_payload(final["supervision"]["value"]) 构造返回记录，退出真正的 _local_publication_scope，_local_supervision_transition 再 check_active 和 _check_optional_sources，complete_supervision_plan 才可能正常返回。双回执不能区别上述步骤。

- 之后 _b_t3_supervision 还要 to_payload 并核对计数和 original_time，调用者才检查真实 observation/context、supervision decision、伪造 reference 的拒绝、_VisualEpisode.check_active、remaining_app_seconds 和外部 UTC 边界，最后才轮到 +1 日及独立 hard-bound。原证据不能指认这些阶段实际进入。内存原进程仅证实进入 complete_supervision_plan；其 job 库保存修订3。纯解码从两份内存来源记录测到聚合 CPU 中位比 0.855，尚无该进程真实 getter 锁计时。

## 判别一：SQLite 第14笔提交后的返回记录解码

- 新可证伪假设是：在 14 已持久化以后，_local_mutate 的返回对象仍同步完整重放监督修订4；或返回构造已很快，主要耗时集中在后续反复读取的来源验证。优先选实际第14笔而不是再测第13笔。先检查既有 profile/回执是否含同一 revision4 父操作与返回调用；足够则直接复用。

- 唯一允许的短隔离步骤是在 B0/G3/UTC 全部释放重资源时从完整冷副本只读提取第14笔 complete_updates.supervision.value，核验事件库 current supervision 同值和两端回执。保持原候选源码、实际域类、字段、时间、lease/receipt、authority 描述与历史内容。只调用源码在 _local_commit 返回后调用的同一个纯域 from_payload 一次，计单调/CPU、输出一致/类型、domain/LocalEnvelope/两个 replay 的局部进入和正常返回次数。若已获合法数据，可在同一工作副本另一次调用真实无 scope 的公开 get_visual_supervision 作为独立读路径比较；不把它称为 _check_optional_sources 已执行，也不重建活 owner。最大两个子进程各 20 s、总 60 s。每个调用一次，禁止重跑性能配对。沿用修订3结果作背景，区别来源、版本和计时方式。

- 若返回构造快速完成且输入输出一致，就能排除“一次孤立的完整修订4返回解码本身消耗剩余数百秒”作为一般解释，不能得出原线程当时运行到此点。若明显变大或超时，保存调用计数和修订差异，下一轮才设计针对新增 history 的修复。若有外部等待、scope 析构、postcommit 重读未覆盖，明确记未知。单次短测不准入新 SQLite 900 s。

## 判别二：真正的内存 reader 与合法作用域

- 已找到 _b_t2_exercise → software_factory → 替换为 InMemoryEventAutonomyRepository → 真 worker.poll_once → episode 回调的既有路径。test_memory_sqlite_publication_wait_requires_current_d 与 test_b_local_writer_requires_private_scope 在真实 session/owner 成立后可读取初始 bootstrap，后者还检验未获 private publication scope 的写拒绝。它们证明同构生命周期 fixture 存在，未证明能按原内存试次 exact bytes 恢复已消失的 _local_tasks，也未证明初始小记录等价于原修订3监督阶段。

- 先在静态源码与已存测试产物中查是否已有这些夹具的锁事件、匹配 scope、输出与 getter/domain/_copy 归属；可将证据连至同一 fixture/run、认证过的 worker 和确切 backend 时才采信。若有既有完备回执停止追加实验。搜索≤45s；不运行整个旧用例。必要时仅允许一个单独的短软件 fixture 鉴别（单进程≤60 s、总≤90 s），通过原 _b_t2_attempt/_b_t2_observe/_b_t2_exercise 正常入口建立新 owner/session，回调在已有合法初始 bootstrap 上执行两次正常公开读取，确认无私有 scope 的 public getter 持实际 InMemory 实例 _lock，记录输入来源/修订、锁进入、域解码与 _copy；若要证明 private 路径，必须靠原正常业务方法自动建立作用域，不能人为进入模拟 scope。即使捕获真实初始读取也只是新 fixture 证据，不与原历史输入作字节相同声明，无真实匹配的监督输入时不得声称已补足原监督证据。

- 若正常 fixture 在预算内未进入观察点，记录阶段、回收进程并结束；不放宽作业或租约期限，不注入 _local_tasks，不伪造 clock/window/authority，不复用已故进程的 handle，不用 SQLite 0.847 或内存纯解码 0.855 填锁证据缺口。

## 调度与准入

- 本轮仅计划，实际后续两个短判别串行，单核、禁网、禁设备/付费、均用独占新目录和启动标记。两个原 900s 节点本轮各 0 次。只有新的局部证据指向可修的具体阶段，独立候选覆盖它且短验收能说明整条三阶段路径存在足够收益时，另立 Astra 计划独立审批长试次。各个单节点只有匹配 JUnit、stdout 和退出的正常终态才可补报告；旧 UNKNOWN、阶段边界、正式研究验收独立保留。

## 输入

|路径|字节|SHA256|
|---|---:|---|
| `AGENTS.md` | 1835 | `afa2f8c3211c5f294c4e9c117bc8ee76506e10087160627100bc11b2c396beec` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-sqlite-exact-string-terminal-20261202/plan.json` | 12411 | `4c64d86f9642688e6411d2e28d56561d53a8f940c5bebcd9f0cbe08fdeed8a90` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-sqlite-exact-string-terminal-20261202/step-report.md` | 743 | `78be9b155efd191b454aa1ff20e45667c6639238faa24765e468b5e239fac090` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-sqlite-exact-string-terminal-20261202/readback.public.json` | 9525 | `526b9c94969fd7fc538bbef2bead05367f94a04b464208ac0c949ec3d22545a3` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-sqlite-exact-string-terminal-20261202/read_candidate_boundary.py` | 5609 | `560ca02ff37e2a9b6b3aba58cc90cf997e90a1f2e1f54b2af5177a7354b64faf` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-memory-exact-string-admission-20261202/plan.json` | 12914 | `0eb737a012ee396c129fae6f98d9a2c4ce81ab4b108e82156bde2d8782b443b9` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-memory-exact-string-admission-20261202/step-report.md` | 828 | `a9934920bee2f615a722619e407df775667dc7d8c66dfa0d17e131b15d07f34b` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-memory-exact-string-admission-20261202/committed-values.public.json` | 3568 | `959a97614fe465ce84b97a5947c1670181b1bda30083f135945a8f01d8561746` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-memory-exact-string-admission-20261202/measure_committed_values.py` | 7697 | `e4fadbdda54cf20f22ea00ca75153d96cb41f0b1b33008ec836a3c7ed77f3ab7` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-exact-string-output-path-20261202/archived-short-trials.public.json` | 34520 | `072907a41be2ee083c6ed45bb94b7fa7809e183b99807dd79ffa0b9e13ae74bc` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-memory-final-boundary-20261202/readback.public.json` | 4191 | `963bfb26474331a6ed9eec919324272b3081329717860c9ff83e4d94f7362637` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-archived-reader-provenance-rerun-20261202/verification.public.json` | 4757 | `7a242ddcc2adb8c5390f4ab3c03aa8d6362cb4efb4e5ba712aa1f0ff3ff64551` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-remaining-retests-01/closure-08/verification.json` | 417 | `ad9173a871f6de83fafd38aaa7715009ceb5a76afe7909ec3589b57a976e1af2` |
| `cache/research/proposal-all-tests-sol62-20261130/utc-exact-string-01/original-sqlite-single/verification.json` | 418 | `fca70421379ce3e4883e120f78e170bf52b42c6aa075ae61acc7a8ab7cd46e50` |
| `cache/research/proposal-all-tests-sol62-20261130/utc-exact-string-01/original-sqlite-single/basetemp/test_local_new_schema_ignores_0/sqlite-1/events.db` | 33939456 | `81d82c1b2a564150bb9a84d5db97d0324338d5e6da405a3fe39efc9dfa886a59` |
| `cache/research/proposal-all-tests-sol62-20261130/utc-exact-string-01/original-sqlite-single/basetemp/test_local_new_schema_ignores_0/sqlite-1/events.db-wal` | 12421832 | `b3a2e3a9b48ffa258ad5f3d473688202b54cb6fb72d226956da9cb494f6248ae` |
| `cache/research/proposal-all-tests-sol62-20261130/utc-exact-string-01/original-sqlite-single/basetemp/test_local_new_schema_ignores_0/sqlite-1/events.db-shm` | 32768 | `b0db7cdc2f2ab8ec710ab913c9376d47c283c1c03095c62a726d8581ef2fc4a6` |
| `cache/research/proposal-all-tests-sol62-20261130/utc-exact-string-01/original-sqlite-single/basetemp/test_local_new_schema_ignores_0/sqlite-1/runtime.db` | 28319744 | `730206137d7c9a074bca2255e0680f214619264cb3b655608a04e152ada06db6` |

## 源码

|路径|历史 SHA256|当前 SHA256|
|---|---|---|
| `tests/test_operational_runtime_closure.py` | `4faa09f6701241acd2316571595ff023a636653ccd3356f3133276efc4806440` | `4faa09f6701241acd2316571595ff023a636653ccd3356f3133276efc4806440` |
| `tests/test_visual_worker_factory.py` | `5f99a6bf6e9850875423a5a9eca5f47bbe88e4ff12b97048f218de19b76c57f9` | `5f99a6bf6e9850875423a5a9eca5f47bbe88e4ff12b97048f218de19b76c57f9` |
| `src/cloud_edge_robot_arm/vision/worker_runtime.py` | `7c1ad5a70c65b5b20be6552dc04fbfbb4ce4aa5ecb39bf965ceb23dab98ccb3c` | `77ceeecfe3b3133c5ec36bbc3a7b60ad53b24cd35ced2cbdd8cce26b6d565c80` |
| `src/cloud_edge_robot_arm/vision/operational_windows.py` | `1d4a55e578d35f56247439348cef31aca48b2aaf38d04968c1b45766369dda5e` | `1d4a55e578d35f56247439348cef31aca48b2aaf38d04968c1b45766369dda5e` |
| `src/cloud_edge_robot_arm/vision/local_temporal.py` | `c8a5a5a45d80a9123708125e18528b5b083c388ee389a81e44536ae84dad5f9c` | `81a5cb3e581da21d8ed460cdac186e2e4c05da334fba539961d33ce515aca867` |
| `src/cloud_edge_robot_arm/vision/execution.py` | `69f2c1b7dabc0106697eb656bff67da331d4b5386433ae62b9f4f9ff094189f0` | `3926212b616503724ce59d548ab67d69454808548eb381f491d33580e7a555e9` |
| `src/cloud_edge_robot_arm/vision/supervision.py` | `0f2d9343b4e69305af14072b78ce54e3f088212a8de85e2f9ec65998a015de61` | `0f2d9343b4e69305af14072b78ce54e3f088212a8de85e2f9ec65998a015de61` |
| `src/cloud_edge_robot_arm/repositories/event_autonomy/protocol.py` | `3e4291d300398dbae41034ae728838eaf38769e65b4f6124c2423041fd3ae306` | `3e4291d300398dbae41034ae728838eaf38769e65b4f6124c2423041fd3ae306` |
| `src/cloud_edge_robot_arm/repositories/event_autonomy/memory.py` | `149950ca17b9e1bac21a05a8f45e9d6f8f8f501ff714ca2ac7c996bb333de927` | `149950ca17b9e1bac21a05a8f45e9d6f8f8f501ff714ca2ac7c996bb333de927` |
| `src/cloud_edge_robot_arm/repositories/event_autonomy/visual_supervision.py` | `1c2c2a8e2bbfa61ae196cfa2eb36e285a891e6f4420174e56d864d3cfc93d16c` | `1c2c2a8e2bbfa61ae196cfa2eb36e285a891e6f4420174e56d864d3cfc93d16c` |
| `src/cloud_edge_robot_arm/simulation_runtime/sqlite_repository.py` | `6e1ae6471e5d75c195057e1f8e1f90854b1efcfe21f21660bd0a7d75a6d21eb2` | `6e1ae6471e5d75c195057e1f8e1f90854b1efcfe21f21660bd0a7d75a6d21eb2` |
