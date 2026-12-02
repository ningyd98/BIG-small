# 真实监督记录的短时离线解码成本计划

gpt-6.2-astra；仅计划。历史 d3c4919f5ba178ee6cb70e952d6806fde1a0e4f7，对照 ed81a77c9f27a6e092d34970b44481967ccbcfc1。

## 目标与证据

- 两端冻结物证独立定位到监督修订 3、RESERVE_PLAN。约 3.95 MB 指整个发布载荷，监督值本身大小待提取测量。内存方法在 822.505 秒首次观测进入，之前 ground_and_route 已耗约 231.837 秒。历史运行不是 codec 基准；这次只问真实、完整、脱离执行的监督记录做一次安全解码是否昂贵，以及成本能否具体归到历史验证。

## 固定源码与离线条件

- 预检已报告历史 Git 树有 143672 个文件、约 12.11 GiB。保留原 commit/tree 锚点，仅从 d3c4919f 的同一 Git 对象用 git archive <commit> -- src pyproject.toml 导出完整 src/ 包与 pyproject.toml 到专用只读副本。核对 src 子树 OID、pyproject.toml 字节 SHA、导出文件的全路径集合及每个源码文件字节与历史 Git blob 一致。根目录历史 evidence、datasets 不展开。只有出现明确的本地资源读取依赖，且能证明路径与该试次 codec 有关时，才允许串行从同一 commit 按精确路径追加 manifest/asset 并记录 Git blob、字节数和 SHA；缺失来源不明则停止，不退回全树导出。

- 固定原解释器与独立禁网依赖环境；从与现有 checkout 无关的空工作目录启动，清除继承的 Python 路径和用户 site，防止 editable 安装/finder 把项目包指回当前树；仅将独立历史 src 放入项目搜索路径。各测量子进程在计时区外预检导入并在结束时枚举实际加载的项目模块，记录限定名、解析后的 __spec__.origin/__file__、包搜索路径和源码 SHA，逐项核对历史副本及对应 Git blob；拒绝当前工作树、外部项目副本、逃逸符号链接、无从核验的 loader/仅字节码模块。第三方与标准库仅允许固定依赖环境/标准库根，记录解释器与依赖元数据。若超时未取得最终导入清单，不以该次结果证明全程导入来源；允许计时区外的预加载与准入守卫以便失败闭合。ed81a77c 仅作只读哈希对照。保持单 CPU、禁网/付费/设备并与 B0 错峰。

## 最小完整输入

- 沿用既有冷读证据与方法，在私有新目录复制 sqlite-1 的 runtime.db、events.db 及 events.db-wal/-shm 全套，复制前后核对 SHA；只在完整冷副本以 mode=ro/query_only 读取。按 13 项已匹配的 operation ID、双端回执与修订，唯一选择 visual_local_tasks_v1 的监督行。取 value_json 的完整 UTF-8 原文为 S3；以 SQLite CAST(value_json AS BLOB) 核对精确字节数/SHA，解析后与该操作 complete_updates["supervision"]["value"] 深比较。复核 schema、修订、RESERVE_PLAN、原始时间/lease/evidence/source/history 大字段完整性，记录只含摘要的清单。不能证明同一语义或出现多个候选即停止。

- 同链的初始化或最早修订（优先 supervision revision 0）作真实短历史控制 S0，从已确认的操作 complete_updates 中取完整 supervision.value；若只有嵌入对象，明确记录其原父字节 SHA 与序列化方法，不虚称为历史原文。同一确定性 JSON 序列化/数值类型处理供 S0/S3 公平比较；测 from_payload 时先用私有已解析对象，不剪除/伪造租约、时钟、签名、回执、旧历史或许可字段。原始 DB 和输入对象只保存在私有区，不上传。

## 短预算设计

- 单次串行；本轮整个提取、导入、测量及异常清理硬限 120 秒。每个以下子进程独立外部单调时钟硬限 15 秒含导入，TERM 后最多 2 秒 KILL/reap；先写启动意图，退出原因/实际耗时独立记录。只执行列出的每组一次，不自动增加采样或时长。可先预建只读 Git 工作副本，运行门槛不满足先停止。

- A 以同一解释器对 S3 仅做完整 JSON 解析、检查 schema/修订和序列化相等，记录 bytes、CPU 与 wall。B 对完整 S0 做一次真实 VisualSupervisionRecord.from_payload；C 对完整 S3 做同样调用。每次 from_payload 之前将 parse/import 完成标记刷盘，起止分别采 perf_counter_ns 与 process_time_ns，确保导入和序列化不计入 codec 本体；结束后独立核对 to_json 的解析结果和输入深相等、类型为对应的本地监督记录、修订及原始时钟/lease 字段保持。C 的输入来自相同序列化路径，单列 S3 原文解析成本。

- D 只在 C 已进入 codec 且 B 有有效结果时，于独立子进程对同一完整 S3 且仅该单次 from_payload 开启标准库 cProfile，输出白名单函数的 primitive/total calls、tottime/cumtime：LocalEnvelope.from_payload、_history、_replay_supervision、_replay_bootstrap、_semantic、_copy、decode_local_payload。保留实际出现/缺失的函数，嵌套 cumtime 不相加；D 不作为未插桩耗时。仅正常退出才读完整 counters，超限不得杜撰调用数。若 C 超时且 D 也未完成，报告已进入 codec 的有界事实和不能归因的缺口，不加长。

- E 最多一次负对照：仅在完整 S3 成功解码后，用独立派生副本按历史 _history 规则选择确会校验的一个既存历史状态摘要，翻转其中一位而保持类型、字段、全部租约与其他原件相同。事先记录源码校验行、字段路径、预期拒绝类别；若无明确被验证字段则不要替换为任意输入，记负对照不具备前提。确认拒绝且原输入哈希不变。意外接受须停止并另立 Astra 计划，不能据此直接下安全结论。

## 判读与修复门槛

- A 是解析负载控制，B 是低修订完整控制。报告实际差值、倍率和时钟精度，过小无法稳定区分或命中上限只给界限；不从单次比较推导复杂度阶数。若 C 相比 A/B 显著增加且 D 具体显示历史重放/复制函数占时和重复次数，将“这份完整监督值的一次验证”定位到具体函数，列出真实调用者是否经过该路径、仓库缓存/可信路径的适用条件。若 C 快速，不能将耗时归给单次公开 codec，转而只读核对 assert_supervision_plan_pending 的调用次数、来源/租约读取、frame.digest 或其他重复工作；若 D 指向其他函数则按所见改假设。不能把剖析条件下的慢、一次成功解码或派生失败写成运行时热点、真实权限确认、任一 UTC 测试通过或物理成功。

- 交付每组命令模板、输入/源码 SHA、阶段时间、退出/信号、匹配的函数表和控制结果。无完整输入、验证与对照不能闭环时保留未证。本轮不启用两个 900 秒节点，不修改验证器、真实运行时期限、profile、状态机或安全门槛，不调用 _trusted/_from_verified_json 等捷径。任何优化须另立 Astra 设计与 RED，保留完整验证及篡改拒绝等价性。

## 输入

|路径|字节|SHA256|
|---|---:|---|
| `AGENTS.md` | 1835 | `afa2f8c3211c5f294c4e9c117bc8ee76506e10087160627100bc11b2c396beec` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-memory-final-boundary-20261202/plan.json` | 13266 | `da64877578c3d9dc925944ce101b9fa09ebfa3ef6ea9f3703234f512d201ed45` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-memory-final-boundary-20261202/step-report.md` | 1143 | `e2cd456382999e5d1c99aaf0b1ee69de271129df9533464fe7f7fa8297bf767a` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-memory-final-boundary-20261202/readback.public.json` | 4191 | `963bfb26474331a6ed9eec919324272b3081329717860c9ff83e4d94f7362637` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-sqlite-cold-attribution-20261202/plan.json` | 11511 | `4a4c870aa7bc1e202e93b92a12b3f1b9d749b8b8c5dc3b6c5613b0839c29265b` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-sqlite-cold-attribution-20261202/step-report.md` | 960 | `919a762ef43b35f3e6d20f4b5f6c7740d0c747efa6a6a132e6b1ebc8bbae088f` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-sqlite-cold-attribution-20261202/readback.public.json` | 7604 | `ce78045d1f1b06b1f5e8e953cb024ba7facd118002acc2e064fbda2bc5aa7914` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-sqlite-cold-attribution-20261202/read_cold_sqlite.py` | 6161 | `5f2a76822871a3c1b9361a6189d4f3ca982ae098ca5935d46c4137eeccab21b6` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-memory-final-boundary-20261202/read_final_boundary.py` | 5612 | `cd71ee5ecd1af8b6590fb30666b773e4ca5bf734b2591a38fd1cefb6a738d2bb` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-remaining-retests-01/closure-07/verification.json` | 417 | `0f9f789506fc850ddb3465e37b5abd3f1a96f6dcb7ced6e74237f9403f0cfbf0` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-remaining-retests-01/closure-08/verification.json` | 417 | `ad9173a871f6de83fafd38aaa7715009ceb5a76afe7909ec3589b57a976e1af2` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-remaining-retests-01/closure-08/basetemp/test_local_new_schema_ignores_0/sqlite-1/runtime.db` | 22392832 | `39a2c744d36ab53ded1b354f7d86aed82c1d4ccb3a0bb6d130d3cdf6ec85157f` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-remaining-retests-01/closure-08/basetemp/test_local_new_schema_ignores_0/sqlite-1/events.db` | 27529216 | `7c0d7337c7844dea6cd293dca81fcb6789ea439327a6623e90089f005d070492` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-remaining-retests-01/closure-08/basetemp/test_local_new_schema_ignores_0/sqlite-1/events.db-wal` | 9970432 | `59fa4c71780d1473631d8ab1f08bdeb0dfa2924804f6307e5efefb88605fad45` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-remaining-retests-01/closure-08/basetemp/test_local_new_schema_ignores_0/sqlite-1/events.db-shm` | 32768 | `f69dcd7b687e77229b327141a7ddafffa41ea6b2a85c6f313313d616ba836fc2` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-memory-supervision-observation-01/code-observations.tsv` | 444 | `28b1075ab0509756226947456eb0f2ae5a5348b43243b44cdc3802f98cbd7839` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-memory-supervision-observation-01/verification.json` | 582 | `59c2d402a6357f82008d02934cf940e4f0c4f4141ad2f985c9b36e19f0ddb7bc` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-memory-supervision-observation-01/basetemp/test_local_new_schema_ignores_0/memory-1/events.db` | 327680 | `851199f0503d55c003d9fc1b638846e4a9e4b43474aaf4c95fb5bb453af506a8` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-memory-supervision-observation-01/basetemp/test_local_new_schema_ignores_0/memory-1/runtime.db` | 22323200 | `2a8b6836d84de66df145b5ec60947c45db6a5abcdfd756e3372a843bdd8e0b9a` |
| `.venv/bin/python` | 8020928 | `e50d468e8b0adfb05733f5b87b3cff34829c4a8c1aea50c865aa8bdfe4bb150f` |

## 源码

|路径|试次 SHA256|对照 SHA256|
|---|---|---|
| `src/cloud_edge_robot_arm/repositories/event_autonomy/visual_supervision.py` | `1c2c2a8e2bbfa61ae196cfa2eb36e285a891e6f4420174e56d864d3cfc93d16c` | `1c2c2a8e2bbfa61ae196cfa2eb36e285a891e6f4420174e56d864d3cfc93d16c` |
| `src/cloud_edge_robot_arm/vision/local_temporal.py` | `c8a5a5a45d80a9123708125e18528b5b083c388ee389a81e44536ae84dad5f9c` | `c8a5a5a45d80a9123708125e18528b5b083c388ee389a81e44536ae84dad5f9c` |
| `src/cloud_edge_robot_arm/repositories/event_autonomy/memory.py` | `149950ca17b9e1bac21a05a8f45e9d6f8f8f501ff714ca2ac7c996bb333de927` | `149950ca17b9e1bac21a05a8f45e9d6f8f8f501ff714ca2ac7c996bb333de927` |
| `src/cloud_edge_robot_arm/repositories/event_autonomy/sqlite.py` | `e0556227df7643293bf0fd9dc835b0477a3c38a539df7306d55a3ab09078ea0a` | `e0556227df7643293bf0fd9dc835b0477a3c38a539df7306d55a3ab09078ea0a` |
| `src/cloud_edge_robot_arm/vision/worker_runtime.py` | `7c1ad5a70c65b5b20be6552dc04fbfbb4ce4aa5ecb39bf965ceb23dab98ccb3c` | `77ceeecfe3b3133c5ec36bbc3a7b60ad53b24cd35ced2cbdd8cce26b6d565c80` |
| `src/cloud_edge_robot_arm/vision/execution.py` | `69f2c1b7dabc0106697eb656bff67da331d4b5386433ae62b9f4f9ff094189f0` | `3926212b616503724ce59d548ab67d69454808548eb381f491d33580e7a555e9` |
| `src/cloud_edge_robot_arm/research/clock.py` | `9ac9da7134054f9173a410f6ab6f63f0f346e85bb3f6e48ebd31a36d8904c134` | `abe6f84ff6dcfacc3ae36168db178e5819e7deb76a234b2feba41bef2b455ed4` |
| `src/cloud_edge_robot_arm/vision/owner_registration.py` | `bc3b8eab7d3059a40edc81453b15d37777f4d6c4f12ac59344c316636041ff80` | `bc3b8eab7d3059a40edc81453b15d37777f4d6c4f12ac59344c316636041ff80` |
| `src/cloud_edge_robot_arm/simulation_runtime/operational_lease.py` | `caece25a750292a58a4bc6ebc585cd294d19bf8138692d0c3c792cfa0df87f54` | `caece25a750292a58a4bc6ebc585cd294d19bf8138692d0c3c792cfa0df87f54` |
| `src/cloud_edge_robot_arm/simulation_runtime/sqlite_repository.py` | `6e1ae6471e5d75c195057e1f8e1f90854b1efcfe21f21660bd0a7d75a6d21eb2` | `6e1ae6471e5d75c195057e1f8e1f90854b1efcfe21f21660bd0a7d75a6d21eb2` |
| `tests/test_operational_runtime_closure.py` | `4faa09f6701241acd2316571595ff023a636653ccd3356f3133276efc4806440` | `4faa09f6701241acd2316571595ff023a636653ccd3356f3133276efc4806440` |

## 导出对象

历史 src 子树为 `c341e76854c0b66316ccd8d212d54ac964e81f7a`，pyproject.toml 的 SHA256 为 `42fdefae6dff25d26e3ded9ab39c7910ee8116f4aed2e9d8f60eee23809e0933`。
