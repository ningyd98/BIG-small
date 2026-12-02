# SQLite local reader 跨请求校验复用的静态预复核

gpt-6.2-astra。提交 08a99340d4412c0b443b4f2860cd60b7471bb3b6。

## 计划和执行范围

- 本轮只读核对 08a99340 相对 3cc47696 的变更、可达调用图和运行时验证器依赖，再据此决定可实施的最窄候选。输入 SHA 固定于本轮；未启动任何测试、codec、getter 或基准。

## 已完成的静态安全复核

- 08a99340 修改 sqlite.py 中 legacy getter 及相应验证，不改 protocol.py 的 local public dispatch → _local_read_record → local_get_unlocked → from_payload。SQLite 旧摘要 e0556227df7643293bf0fd9dc835b0477a3c38a539df7306d55a3ab09078ea0a，新摘要 13f152693246afd4533b0eceb83d7d3f1070341538a93ee191b66d1eca46e8a2。既有四读证据证明旧 local 路径的重复解码，不能用新 legacy 缓存覆盖这一事实。

- LocalEnvelope.from_payload 先复制并 canonicalize 输入，核对 original/decision/transaction 的 operation、job、lease、epoch、generation 等内容绑定，再执行 _semantic 与 _validate_nested_local。_domain→operational_windows._validate_domain 明确对归档 pid、clock 描述和常量作字段核对，未调用 os.getpid、系统时钟或 issuer；_validate_references 为描述验证。与之相对，_local_scope_for 明确读取实际 pid/thread 并验证活动 repo/view/session/worker。此入口检查每次都应保留。仅检查局部无 now() 不能证明整条任意 envelope 的跨请求纯度。

- 已定位具体可达分支：_replay_bootstrap 行 1059/1167 与 promotion 行 680 可走 _proposal_projection；行 861 起对 TaskContract 及嵌套 Pydantic 类的 model_fields 做集合校验并 deepcopy FieldInfo，create_model 后 validate_json。行 939 起的历史 promotion/requirements 会读 _PRE、_POST、WORKER_CONDITION_REGISTRY 与版本。它们是仓库中的构建策略；只读搜索在 src/tests 未找到 TaskContract.model_fields 的运行期重赋或 _PRE/_POST 写项的受支持业务入口，不能仅凭 Python 可猴补就认定存在生产安全故障。不过当前缓存提案的键并不包括有效验证 schema/策略，源码也未提供覆盖其间所有变化的正式版本或冻结协议。

- _validate_nested_local 遍历描述性 dict/list，凡 schema_version 在 FIELDS 内即递归进入 LocalEnvelope.from_payload；顶级限定 bootstrap/supervision 不能限制传递 tag 集。_model 调 model_validate_json、model_dump，再比较 canonical 输入输出。已核对实际调用包含 RobotState、RGBDObservation、SupervisionContext、TaskContract、RecoveryBudget、SkillExecutionResult 等；TaskContract 有显式时区及 valid_until>issued_at 等输入关系检查。其他模型/所嵌子模型允许 default_factory 和 Pydantic validators；部分合同类型声明 utc_now 默认工厂。此事实不是“已知合法 S3 读取了时钟”的证据：字段已完整提供时默认通常不执行，缺字段还受 canonical 等价防线约束。当前未建立覆盖所有可接受嵌套模型、default factory、_semantic 依赖和属性路径的可达无时钟/主体/注册表闭包，也没有验证器版本化协议。全记录跨独立请求复用因此不具备实施证明。

- R315 的 ContextVar/token 数据仅在单个最外层解码内有效，finally 重置；既有 R315 测试包含 Context 隔离与注册表快照。它不能证明将成功延长至另一请求安全。保留完整 reader、history、_model、scope、lease、事务或 backend 读取行为；暂停此前拟议的跨请求成功缓存，不增模型/策略哈希白名单、不构造未经校验的 carrier。

## 可直接实施的替代候选

- 仅允许在 local_temporal._copy 入口对 type(value) is str 的精确内置不可变字符串直接返回同一 value。探针和产品分开。原逻辑对确切 str 已先通过 type(value) in (bool,str)，再通过 isinstance(value,(bool,str)) 返回自身；这两个谓词对精确内置 str 恒真。新分支只做身份比较，其余输入原有代码顺序保持，包括 str 子类、恶意自定义 metaclass 的比较副作用、虚拟 Mapping 优先、整数限幅、NaN/Inf、重复 key 及错误消息。不得将 str 改成 isinstance，不扩展至 bool、list、dict 或可变结构。该方案能省去确切 str 上的重复判定，是否足以改进完整读取待测。过去 body 去重仅 ~1.1%，来源与本方案不同。

- 实施前用标准库对已冻结 S0/S3 和 bootstrap 的规范 JSON 做类型普查（只计实际值，另列 key，key 不作该递归 _copy 的值）；在基线加外部透明计数仅测一次，确认实际精确 str 比例和基线二次 isinstance 判定。先在使用真实输入的隔离候选写独立结构 RED：透明委托仅计目标精确 str、返回真实 builtin 判定结果，来源已知、最终成本断言 RED。候选 GREEN 要求该 str 的多余 isinstance 次数归零、所有负例与别名测试原样通过，其他类型不得出现额外 ABC 分类；无实际正向工作量立即停止。

- 在独占 CPU、B0 空闲时按既有冻结输入进行三组 AB/BA/AB 对照，基线及候选各3次短时 SQLite 成对 getter，比对输入/输出、回执、来源、lock/scope 和 replay 次数（此候选应保持完整次数）。每子进程≤45 s、整体测量≤240 s。每类的 CPU 中位比均≤1.02 且两类聚合 CPU 中位比≤0.95，至少两组改善，墙钟中位比≤1.05；不达则保留结果并停止，不能替代为 body-copy 或跨请求缓存。原候选“第二读取 replay 0”是缓存专属验收，撤回缓存后不得用于本替代候选。仅在单一源码变化、类型行为、严格历史篡改/错误、安全负控、原相关测试及真实 reader 计数均符合且有性能收益后才可提交。

## 长节点独立边界

- 承接上一计划，SQLite 原 UTC 节点仅在替代候选短时门禁通过、确认同路径获益及 B0 结束独占后，可用既有单次 900 s 外层墙钟与 5 s 清理，完整 nodeid/三个时序阶段和 profile/业务 TTL 保留。两计划合计一次，不自动重试。memory 启动预算仍为零，若以后另轮证实其真实瓶颈并有独立收益和授权，另行准入一次 ≤900 s。既有两个 UNKNOWN 保留，只有对应完整终态/JUnit 能解决 pytest 缺口。

## 核验输入

|路径|字节|SHA256|
|---|---:|---|
| `AGENTS.md` | 1835 | `afa2f8c3211c5f294c4e9c117bc8ee76506e10087160627100bc11b2c396beec` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-verified-durable-reader-20261202/plan.md` | 13912 | `edd2da1c8805670aa97a86f64e524f2b9a98ba2f787bf76d78ae22ac3fa4647a` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-verified-durable-reader-20261202/plan.json` | 15971 | `0c9942cbf78e4683c38e2be2b5ff798041b50d4ee6f9022d86a61368b134dcb9` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-archived-reader-provenance-rerun-20261202/verification.public.json` | 4757 | `7a242ddcc2adb8c5390f4ab3c03aa8d6362cb4efb4e5ba712aa1f0ff3ff64551` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-supervision-copy-performance-20261202/copy-performance.public.json` | 10692 | `e4b44056cd183135beb6f0ad691034fa75bb659ceb75a8455c19b7edf8e348cb` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-supervision-codec-cost-20261202/codec-cost.public.json` | 6668 | `c32544619a0265dccc8e2c5fb3b51a725afce99938fe49ec8f187b3b1703c0bc` |
| `tests/test_local_temporal_copy_dispatch.py` | 8161 | `51cf42610d1b4c5c6be7594e038e0b54645368763bb38540383a6fb35a8cc437` |
| `tests/test_local_temporal_decode_memo.py` | 17438 | `5f0f7b3d8c406fadef8e4b121e46e7808255ae253a1f5cf5352e7f10f018ea18` |
| `tests/test_sqlite_bootstrap_exact_row.py` | 5290 | `9433d3e646d6c55b9392f3272fb0075c17b0daae3042590834126959ec37111e` |
| `src/cloud_edge_robot_arm/repositories/event_autonomy/protocol.py` | 28443 | `3e4291d300398dbae41034ae728838eaf38769e65b4f6124c2423041fd3ae306` |
| `src/cloud_edge_robot_arm/repositories/event_autonomy/sqlite.py` | 151515 | `13f152693246afd4533b0eceb83d7d3f1070341538a93ee191b66d1eca46e8a2` |
| `src/cloud_edge_robot_arm/repositories/event_autonomy/memory.py` | 90987 | `149950ca17b9e1bac21a05a8f45e9d6f8f8f501ff714ca2ac7c996bb333de927` |
| `src/cloud_edge_robot_arm/repositories/event_autonomy/visual_bootstrap.py` | 54779 | `6285530f111e810c009b2ff2a8000872445c4deaab88a81d01ed82276621845e` |
| `src/cloud_edge_robot_arm/repositories/event_autonomy/visual_supervision.py` | 40378 | `1c2c2a8e2bbfa61ae196cfa2eb36e285a891e6f4420174e56d864d3cfc93d16c` |
| `src/cloud_edge_robot_arm/vision/local_temporal.py` | 121341 | `c8a5a5a45d80a9123708125e18528b5b083c388ee389a81e44536ae84dad5f9c` |
| `src/cloud_edge_robot_arm/vision/operational_windows.py` | 51050 | `1d4a55e578d35f56247439348cef31aca48b2aaf38d04968c1b45766369dda5e` |
| `src/cloud_edge_robot_arm/vision/worker_runtime.py` | 155978 | `77ceeecfe3b3133c5ec36bbc3a7b60ad53b24cd35ced2cbdd8cce26b6d565c80` |
| `src/cloud_edge_robot_arm/simulation_runtime/operational_lease.py` | 43368 | `caece25a750292a58a4bc6ebc585cd294d19bf8138692d0c3c792cfa0df87f54` |
| `src/cloud_edge_robot_arm/contracts/models.py` | 44640 | `144c14056d9f7e640a60b1fd8cfd5d99009afc0ffd76c416df713f62b3cc647c` |
| `src/cloud_edge_robot_arm/vision/worker_owner.py` | 26889 | `de95ed7cdf6b960e00598cde4b4a157ba7276040cd9d60980b5348b063ff359b` |
| `src/cloud_edge_robot_arm/vision/owner_registration.py` | 49121 | `bc3b8eab7d3059a40edc81453b15d37777f4d6c4f12ac59344c316636041ff80` |
| `src/cloud_edge_robot_arm/vision/observations.py` | 11603 | `1114e6b2de4107ae516f12f8972fcb3b6f71eae7ae5a45bf93adfeb4aa673bb8` |
| `src/cloud_edge_robot_arm/vision/supervision.py` | 2800 | `0f2d9343b4e69305af14072b78ce54e3f088212a8de85e2f9ec65998a015de61` |
| `src/cloud_edge_robot_arm/cloud/planning/models.py` | 6585 | `54a83b33bf3f31c0a7efe4485f7f1f651578a342377787cd88ca18429173912d` |
| `src/cloud_edge_robot_arm/edge/evidence/conditions.py` | 12574 | `cb46973249c6bc122b45c33bdcf5ba92a3caa84682f174d9f3dff84f47dc3f39` |
