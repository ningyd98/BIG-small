# B0 legacy SQLite bootstrap 完整行严格回放复用

gpt-6.2-astra · 2026-12-02

## 证据与范围

3cc4769643abf73aa447b86bd9650bf8c90a6fbb。新场景984567 的真实8步批为3.845285868 s，bootstrap_sqlite 独占3.364728100 s（87.50%），在8/8个步区间及两个批边界居首。74次实际_SQLite getter、74次from_json、74次from_payload，revision 3和1,089,024字符相同；组级222个嵌套入口不能计作222次 SQL。source_files 145.485700ms（18次），physics_control 4.160557ms，RGB-D 15.022184ms，零命令/云/故障，原生进程exit0。仅同一revision和长度不足以证明所有历史调用的payload逐字相同，本轮以读取当下全行精确值判定。原末态冷行的大小和两套冷读继续分别保留。目标为正常 legacy SQLite 已完全验证行的重复历史重演；不触及UTC监督源修复、Memory或local operational bootstrap。

## 最小设计

在 SQLiteEventAutonomyRepository._visual_bootstrap_locked 的现有查询和事务内，始终 SELECT * 真实读取。借鉴同类 _visual_supervision_locked 的精确值验证思想。每个 repo 实例最多保留最后一条经过完整校验的 legacy VisualBootstrapRecord 行，避免按任务无限积累百万字节。身份为八个完整 SQLite 列的精确值及其存储类型（bootstrap_id、job_id、run_id、episode_id、revision、definition_hash、record_hash、payload_json），须相同，不能用 revision/digest/长度/前缀代替原 payload 比较。仅当原严格解析返回 type(record) is VisualBootstrapRecord 才允许保存，local 子类始终走原严格路径。在新repo/重开、缺行、任一列不同、local schema、类型不符时原样完整重演、核对全部原索引；校验成功后再发布缓存，失败/缺行可直接清除旧值。所有正常写入、跨连接写入、rollback、CAS和幂等路径继续在原锁/事务下读DB。不同连接或线程不能共享可变来源；仓储关闭时释放该实例的大行缓存。保留数据库schema及原读写API。

## 返回值和兼容

命中时用此前严格构造的标准化不可变 JSON 生成全新 detached legacy 对象（内部受控构造器仅由该已验证分支使用），或等价的严格隔离机制。不得保留并返回同一对外可变 Python 对象，禁止公开任意字符串→已验证记录构造器。注意 SQLite 输入文本可含无语义空白而 record.to_json() 经 canonical；身份比较用 DB 原串，返回必须和完整验证后 canonical 输出、类型、payload、digest及异常完全一致。规范文本相等时可共用相同 str 引用，限制常驻内存；量化一条超大记录的峰值。改变内容后再恢复到同一字节，在当前事务真实读取与全部身份相同的条件下可复用，后续授权一律经原始 lease/角色源/业务期限/CAS。无缓存字段的旧诊断若直接 object.__new__ 模拟 repo，修订新测量夹具初始化或以默认空状态兼容，不允许绕过正式仓储构造来宣称正常入口通过。

## RED/GREEN软件准入

在两独立新 SQLite repository/连接中从合法原工厂生成 revision/lease 真实的软件记录，另对已关闭984567事件库字节副本读公开入口。原pytest失败证据与封存输入先固定。针对新功能的预期RED：同一行连续N次严格SELECT计数=N，但from_json/history完整重演应为1（原N）；重开/另一repo首读再做1次；缓存不可改变返回对象隔离。表字段逐项变更、同长同revision伪造请求或终态、payload重写/不规范空白、删除/重建、跨连接提交/rollback、正式CAS竞争、同源换授权/硬安全/到期、调用者篡改返回对象及local子类带本地时间证明必须保持原行为。对每个变体与无缓存原实现作返回值/异常/哈希对照，故障注入仅针对独立临时数据库；保留原历史重演和租约校验回归、源检查计数与完整53文件核验。缓存命中只减少严格解析回放次数，不得减少真实SQL次数。两套真实原行副本/软件小行测试冷/暖至少1+8次，用相同预注册计时与完整行 getter；测 CPU/wall/分配次数、首次冷成本与设备/源码版本。只在双进程稳定收益时称软件优化，并记录没有达到的预算。

## 真实资源下限与后续

原批去除全部bootstrap时间的理想余量仍有480.557768ms，远超8/240=33.333333ms；仅来源文件145.486ms亦高于整批预算。该反事实只作旧场景的上限估算，不能把实际优化后其余工作设为常数。即便软件改进成立，不能由缓存直接开启付费 B0。软件绿色且严格等价、源清单/当前角色重新核对、G3/UTC/codec资源释放后，先以此前方案注册独立无模型原生fixture，选择984568起首个严格物理排重候选（包括984562/984566/984567和所有新增来源），固定一次reset/120步settle、受保护8步分量及原1:1门、原5/10/120安全时限，0动作/0 HTTP。旧984567不重跑。分量实测须验证真实SELECT仍在、热重复解析按预期减少、无新增拒绝/动作并报告剩余最大项。失败止步，依据新原始开销另轮提出受证据约束的优化，不能跳过角色源复核或放宽实时门。只有既定正常32步门与真实新鲜度等祖先准入均通过，才可另按原计划申请正常开发动作槽；正式480及P6D/200来源依旧由各自研究准入判定。

## 执行前复核与隔离

计划阶段只写本轮双文件。实施前再核对所列 SHA、活跃分支和同时修改 SQLite 的独立 UTC 工作；若同文件的监督实现更新，保留其改动并重新界定本轮单一legacy函数/测试差异，出现新根因则另立 Astra。本轮只许 sqlite.py、必要的legacy record私有已验构造及精确回归；不修改早已冻结的监督缓存、worker、TTL、队列交付次序、原生护栏或历史记录。分开保存软件RED/GREEN、冷/暖成本、真实运行与正式验收，各阶段独立报告。

## 输入 SHA256

- `afa2f8c3211c5f294c4e9c117bc8ee76506e10087160627100bc11b2c396beec`  `AGENTS.md`
- `f91ad50d8a5972466f895124e034f93a134f06b113e059edc8e22d6d358323db`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-native-wait-eight-step-profile-20261202/plan.json`
- `4d76e24fae20550d86f6854711200847a9fe62799586e7b8382654461f288454`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-native-wait-eight-step-profile-20261202/run_wait_profile.py`
- `39ecd26d0ce4d4c946137c52ad657e4f53bd21c317a89602b77a6b044c20676b`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-native-wait-eight-step-profile-20261202/wait_timing.py`
- `a81a683d69f1d5ea05026ada1245a58dfbc4ba0d77f47e4f9d4b57ac2b6246b0`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-native-wait-eight-step-profile-20261202/test_wait_timing.py`
- `fc12e49a60cc6e56bae0dbf90896ef9a0d06c47306b1cf9552bfa79382d86f39`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-native-wait-component-attribution-20261202/plan.json`
- `aaef0c592aab2aa35e4bcac1b8c428745e5393071b3b18f79a147147c015fdf0`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-native-wait-component-attribution-20261202/wait-components.public.json`
- `edf2661f5bdaa19b56ac0e7d80a48a8d913deb88cb449d8ed9d2537e29c4c43b`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-native-wait-component-attribution-20261202/measure_original_wait.py`
- `a4e374408f2a91e1e32a7d8cb64b3a039e5c2486f1c04938a9e4c7d399e99067`  `cache/research/proposal-all-tests-sol62-20261130/b0-native-wait-eight-step-profile-01/native-timing.json`
- `9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa`  `cache/research/proposal-all-tests-sol62-20261130/b0-native-wait-eight-step-profile-01/native.exit`
- `268d9065fd46d7a92b06ba1aca1c1a03f304e8eba657b71c3a709ab4fc40f61b`  `cache/research/proposal-all-tests-sol62-20261130/b0-native-wait-eight-step-profile-01/registration.json`
- `7244354c85a7a6db8c8d0f521ed305c4dd46373f212b1b78f3bc363196c7c145`  `cache/research/proposal-all-tests-sol62-20261130/b0-native-wait-eight-step-profile-01/worker-source.json`
- `76db79fa36cafe2eed2a3a0efa035e2cb8e6df4670ad6f94fcbb984b7a034539`  `cache/research/proposal-all-tests-sol62-20261130/b0-native-wait-eight-step-profile-01/case/raw_episode_v3/allocation-ledger.json`
- `1dad987a5ceb45be3ff070e70c0ff12f52a08e562c3f9b387f82ef41e42ef21a`  `cache/research/proposal-all-tests-sol62-20261130/b0-native-wait-eight-step-profile-01/worker-runtime/pilot-run-91828c2b707c488d8019bdcf6f637e85/events.sqlite`
- `91e18f8168cf4bf46b60bcb17d7d3d05570efd444ba9fda41bc25807ffa19ae0`  `cache/research/proposal-all-tests-sol62-20261130/b0-native-wait-eight-step-profile-01/worker-runtime/pilot-run-91828c2b707c488d8019bdcf6f637e85/jobs.sqlite`
- `e0556227df7643293bf0fd9dc835b0477a3c38a539df7306d55a3ab09078ea0a`  `src/cloud_edge_robot_arm/repositories/event_autonomy/sqlite.py`
- `6285530f111e810c009b2ff2a8000872445c4deaab88a81d01ed82276621845e`  `src/cloud_edge_robot_arm/repositories/event_autonomy/visual_bootstrap.py`
- `1c2c2a8e2bbfa61ae196cfa2eb36e285a891e6f4420174e56d864d3cfc93d16c`  `src/cloud_edge_robot_arm/repositories/event_autonomy/visual_supervision.py`
- `149950ca17b9e1bac21a05a8f45e9d6f8f8f501ff714ca2ac7c996bb333de927`  `src/cloud_edge_robot_arm/repositories/event_autonomy/memory.py`
- `81dd1d02e4b264adba731eec07d6921042f933b795af4e68726e29f03b7ee3e2`  `src/cloud_edge_robot_arm/research/pilot_worker.py`
- `77ceeecfe3b3133c5ec36bbc3a7b60ad53b24cd35ced2cbdd8cce26b6d565c80`  `src/cloud_edge_robot_arm/vision/worker_runtime.py`
- `3926212b616503724ce59d548ab67d69454808548eb381f491d33580e7a555e9`  `src/cloud_edge_robot_arm/vision/execution.py`
- `6daf88c45ed1c62836c26085d52b9e388f6e2fc9d451ba8d796defb0386f72d2`  `tests/test_visual_bootstrap_repository.py`
- `e2c0e9db9aec5426997bd2c615f1838c7625452446e8400319cc266269987de7`  `tests/test_visual_worker_runtime.py`
- `01099e0a6199fe2dca1fa15a5c0af5f63e1daaee3b9c992314ea80f5a789c428`  `tests/test_b0_active_snapshot.py`
- `4faa09f6701241acd2316571595ff023a636653ccd3356f3133276efc4806440`  `tests/test_operational_runtime_closure.py`
- `a17e0be7f22729eef7272a6f82fb7e9009a3dedd84bd5984852b6ecb1762995d`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-postfix-native-throughput-admission-20261202/plan.json`
