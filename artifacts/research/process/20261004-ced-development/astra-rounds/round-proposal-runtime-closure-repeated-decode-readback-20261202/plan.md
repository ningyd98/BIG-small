# 两个 UTC 闭包的重复解码调用边界取证

gpt-6.2-astra。当前提交 fb35a709b166d15a7a853b5343dee4c2082fd5a1，历史试次源码 d3c4919f5ba178ee6cb70e952d6806fde1a0e4f7。

## 已有证据

- 两端独立冷读均在第一段 −1 日 UTC、13 条已确认发布、监督修订 3 的 RESERVE_PLAN 停止。内存低频记录只证明方法进入且未见正常返回，SQLite 仅有 120 s 的快照和后期离散锁/大小观测。两种后端均未产生对应终态 JUnit。同步对照两个节点的调用图，分别标记证据覆盖范围。

- S3 单次完整公开解码约 1.565 s。单一已经脱离的 body 重复拷贝从一次降为零后，实测中位 CPU 比 0.9888234283453353，未达到 ≤0.95 的既定门槛。复用现有 A–E、结构 RED/GREEN 和 profile 回执；此次无需复跑任何已有对照。外层应用调用次数不能从单次 codec 的递归计数、13 次写入或冷库状态推得。

## 最小可证伪问题

- H1 在 local 模式命中相同修订的记录时，多次独立 getter 可重新进入完整监督解码。H2 主要重复工作可能位于 bootstrap、publication、original、frame.digest 或其他来源校验。竞争解释为早退、异常、未取得锁或进入其他分支导致后续读取未发生；保留所有未知次数。

- 历史 protocol 安装实际 reader 包装器。按历史源码跟踪有 scope 与无 scope 两条路径，包括原有锁、_LOCAL_MISSING/fallback。_local_read_record 对 get_visual_supervision 命中时走 local_get_unlocked 后调用 VisualSupervisionRecord.from_payload；两个后端分别 json.loads 内存字符串或 SELECT value_json。只有 fallback 路径才可能走具体仓库 _visual_supervision_locked 的 verified-bytes 缓存。必须核对实际 wrapper 安装与 scope 条件，不能用 legacy 缓存推断 local 命中。

## 只读步骤

- 先以历史 commit 的 git show/AST 静态提取完整函数、真实 wrapper 安装点、调用者和 early return 条件；对照当前 HEAD 的哈希和差异，判读原试次只使用历史字节。两个后端各建相同字段的表：调用点/branch、category、直接 decoder、是否有跨次缓存、证据种类、已知次数及上限的成立条件。检索现存测试时序/脱敏日志是否包含 getter 名、同一 operation/revision 或完整输入标识；仅当能绑定同一实际试次、时段和修订时才计入实测。

- 从 complete_supervision_plan → assert_supervision_plan_pending → _check_optional_sources、_assert_supervision_frame_current_source 及其调用点展开；独立记录 _operational_finish、_supervision_transition 的 local 分支。正常通过 pending 验证、执行线程为原 owner 且两次 _check_optional_sources 均成功到达监督读取时，pending 方法内至少可识别三处对 get_visual_supervision 的调用（两次嵌套来源校验加一次直接读取）。逐一注明进入/返回/短路前提，逐次验证同一 raw/修订在其间无写入的条件；两次 frame-current 校验还会读取其他种类记录，不能全部算作 S3。不得将条件数乘以 1.565 s 充作原节点实际耗时。

- 对照已存 S3 与对应冷读回执、不同后端各自的输入摘要和操作版本。优先用公开摘要及已验证私有材料，避免重复复制/重读大 DB；若必须读取，限定既有私有只读副本、核对 WAL 完整性，并仅提取记录键、摘要及修订。把可证的 getter→decoder 数据流、不能在原节点证实的调用次数、两后端的差异分别落表。

## 预算、停止与后续条件

- 本轮只授权只读静态取证：单进程、120 秒累计分析预算、只读取清单和相关符号；优先让出 B0 或其他真实试次的资源，禁网/付费/设备。实验、公开 codec、应用 getter 或两个 900 s 节点的启动预算均为零。产物限一份定位表、复核所用命令和阶段报告，既有证据原字节与分母保留。

- 若已证明多个可达 callsite 但冻结日志缺乏逐次 getter/decoder 记录，结果明确写为“同修订多次解码路径可达，原节点实际次数未知”。若已有计数可复核，使用既有证据闭合。未来仅在未覆盖边界仍决定修复选择时，可另立 Astra 计划对同一真实只读记录、相同 backend getter 的两个连续调用观测局部 wrapper/decoder 进入和返回；该检查只能判定独立读是否复用，需先证明真实作用域/锁一致，不伪造 live authority，不能取得前提即不做。当前不批准额外实验或产品变更。新的缓存或删除来源重查须独立证明时间、租约、代际、篡改和跨事务失效语义。

## 固定输入

|路径|字节|SHA256|
|---|---:|---|
| `AGENTS.md` | 1835 | `afa2f8c3211c5f294c4e9c117bc8ee76506e10087160627100bc11b2c396beec` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-memory-final-boundary-20261202/step-report.md` | 1143 | `e2cd456382999e5d1c99aaf0b1ee69de271129df9533464fe7f7fa8297bf767a` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-memory-final-boundary-20261202/readback.public.json` | 4191 | `963bfb26474331a6ed9eec919324272b3081329717860c9ff83e4d94f7362637` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-memory-final-boundary-20261202/plan.json` | 13266 | `da64877578c3d9dc925944ce101b9fa09ebfa3ef6ea9f3703234f512d201ed45` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-sqlite-cold-attribution-20261202/step-report.md` | 960 | `919a762ef43b35f3e6d20f4b5f6c7740d0c747efa6a6a132e6b1ebc8bbae088f` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-sqlite-cold-attribution-20261202/readback.public.json` | 7604 | `ce78045d1f1b06b1f5e8e953cb024ba7facd118002acc2e064fbda2bc5aa7914` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-sqlite-cold-attribution-20261202/plan.json` | 11511 | `4a4c870aa7bc1e202e93b92a12b3f1b9d749b8b8c5dc3b6c5613b0839c29265b` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-supervision-codec-cost-20261202/codec-cost.public.json` | 6668 | `c32544619a0265dccc8e2c5fb3b51a725afce99938fe49ec8f187b3b1703c0bc` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-supervision-copy-performance-20261202/copy-performance.public.json` | 10692 | `e4b44056cd183135beb6f0ad691034fa75bb659ceb75a8455c19b7edf8e348cb` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-supervision-observation-20261202/closure_local_monitor.py` | 7607 | `60e79aec9cdb51fc73f0f3cb6becc03b1c178a611418c0f2d6bc946d5064f753` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-memory-supervision-observation-01/code-observations.tsv` | 444 | `28b1075ab0509756226947456eb0f2ae5a5348b43243b44cdc3802f98cbd7839` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-memory-supervision-observation-01/thread-samples.jsonl` | 59085 | `fe46bd1b777ba9b731e0d2abd7a4ef1bcbfb50104e8def400f213616140aecdf` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-memory-supervision-observation-01/verification.json` | 582 | `59c2d402a6357f82008d02934cf940e4f0c4f4141ad2f985c9b36e19f0ddb7bc` |
| `cache/research/proposal-all-tests-sol62-20261130/pytest-resume-02/closure-07/audit.json` | 581 | `58f91fc855b8c644679669d3eeaad6d0f6ee4b37e7a36d6d01859b7c0f2fc611` |
| `cache/research/proposal-all-tests-sol62-20261130/pytest-resume-02/closure-07/pytest.txt` | 1536 | `f0176093e357ef8142caece17c43766c2baf41da70712f924ac76ffa1c8d59a9` |
| `cache/research/proposal-all-tests-sol62-20261130/pytest-resume-02/closure-08/audit.json` | 581 | `7645eb2c7580adc9d44333213892940e8b22851dec73493e2d30ef6cf39d7b41` |
| `cache/research/proposal-all-tests-sol62-20261130/pytest-resume-02/closure-08/pytest.txt` | 10499 | `cc06a81cf0e13f3fb3210a18b873b8ff8bfc6f4651bf7bdae0dbcc1802d7841c` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-remaining-retests-01/closure-07/verification.json` | 417 | `0f9f789506fc850ddb3465e37b5abd3f1a96f6dcb7ced6e74237f9403f0cfbf0` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-remaining-retests-01/closure-08/verification.json` | 417 | `ad9173a871f6de83fafd38aaa7715009ceb5a76afe7909ec3589b57a976e1af2` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-remaining-retests-01/closure-08.sqlite-metadata-supplement-01.jsonl` | 26502 | `8e4c4e115d7d909dac540906ac48eb4fb7356e45d017446f7e838d5cfa5fbe60` |

## 源码

|路径|历史 SHA256|当前 SHA256|
|---|---|---|
| `tests/test_operational_runtime_closure.py` | `4faa09f6701241acd2316571595ff023a636653ccd3356f3133276efc4806440` | `4faa09f6701241acd2316571595ff023a636653ccd3356f3133276efc4806440` |
| `src/cloud_edge_robot_arm/vision/worker_runtime.py` | `7c1ad5a70c65b5b20be6552dc04fbfbb4ce4aa5ecb39bf965ceb23dab98ccb3c` | `77ceeecfe3b3133c5ec36bbc3a7b60ad53b24cd35ced2cbdd8cce26b6d565c80` |
| `src/cloud_edge_robot_arm/vision/local_temporal.py` | `c8a5a5a45d80a9123708125e18528b5b083c388ee389a81e44536ae84dad5f9c` | `c8a5a5a45d80a9123708125e18528b5b083c388ee389a81e44536ae84dad5f9c` |
| `src/cloud_edge_robot_arm/repositories/event_autonomy/protocol.py` | `3e4291d300398dbae41034ae728838eaf38769e65b4f6124c2423041fd3ae306` | `3e4291d300398dbae41034ae728838eaf38769e65b4f6124c2423041fd3ae306` |
| `src/cloud_edge_robot_arm/repositories/event_autonomy/memory.py` | `149950ca17b9e1bac21a05a8f45e9d6f8f8f501ff714ca2ac7c996bb333de927` | `149950ca17b9e1bac21a05a8f45e9d6f8f8f501ff714ca2ac7c996bb333de927` |
| `src/cloud_edge_robot_arm/repositories/event_autonomy/sqlite.py` | `e0556227df7643293bf0fd9dc835b0477a3c38a539df7306d55a3ab09078ea0a` | `e0556227df7643293bf0fd9dc835b0477a3c38a539df7306d55a3ab09078ea0a` |
| `src/cloud_edge_robot_arm/repositories/event_autonomy/visual_supervision.py` | `1c2c2a8e2bbfa61ae196cfa2eb36e285a891e6f4420174e56d864d3cfc93d16c` | `1c2c2a8e2bbfa61ae196cfa2eb36e285a891e6f4420174e56d864d3cfc93d16c` |
