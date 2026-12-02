# B0 bootstrap 捕获测试夹具解包修正

gpt-6.2-astra · 2026-12-02

## 原始失败与根因

c35f61801f6bbed804771da2dd946dfb050b66ea。首次执行9个节点均在 durable_plan_wait 的 setup 出错，测试体尚未进入。red.txt 显示新测试第23行构建 RESERVE_PLAN，request_for 在原 helper 第77行读取 record.revision，实参为 (VisualBootstrapRecord, RGBDObservation)，引发 AttributeError。保留原stdout/JUnit/exit及旧测试字节；首次输出不可计为目标功能RED。

## 核实的契约

SQLiteEventAutonomyRepository.initialize_visual_bootstrap_if_absent 的注解是 VisualBootstrapRecord，已有记录直接返回 existing，创建分支返回 VisualBootstrapRecord.from_json(initial.to_json())；protocol 与 memory 同签名，原 helper 已成功拿此 record 形成 RESERVE_INITIAL_CAPTURE。初始 current 赋值正确。advance_capture 完成两次真实状态转换后明确 return result.record, observation。唯一需要解包的位置是 advance_capture 返回处。不要对初始化函数解包，也不要为不存在的 bool 添加断言。

## 限定实施

仅在新测试文件 durable_plan_wait 中将 captured = advance_capture(...) 改为 captured, _ = advance_capture(...)，保留所有既有初始化、真实 SQLite transition、rev=3、关闭及测试断言。保留旧测试 SHA 与可追溯原字节（例如在新私有输出目录保存 preimage），复核生产 sqlite.py 与原计划基线仍相符。任何其它与解包无关失败另立 Astra，不改生产以通过测试夹具。

## 独立RED与验收

仅在一个全新私有前缀（如 b0-bootstrap-exact-row-fixture-red-01）用当前项目解释器执行 tests/test_sqlite_bootstrap_exact_row.py 这9个已固定节点一次，保存 argv、stdout、JUnit、exit与新测试SHA。预期9项进入测试体、0 setup error、8通过、1失败、exit=1。唯一预期RED为 test_exact_row_still_selects_on_each_read_and_replays_once：源码仍对两次真实 SELECT* 各严格解码，前置真实读取和返回对象隔离断言通过，decode.call_count 实际2、预期1。6个索引篡改例、1个同revision篡改与回滚例、1个等价文本/缺行例均应通过。其他失败/缺失/跳过不可当作目标RED。仅此修正轮；计划阶段不运行测试、模型或原生仿真，不改变产品。

## 输入 SHA256

- `afa2f8c3211c5f294c4e9c117bc8ee76506e10087160627100bc11b2c396beec`  `AGENTS.md`
- `c49e3e70c1db4388ef12284cdf7485f208f166db358627b37caa7020d1e0c0bb`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-sqlite-bootstrap-exact-row-replay-20261202/plan.json`
- `00faa329b650829cecde92a3de5ab40f5c0bd1e078d8223bd818e08745e62411`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-sqlite-bootstrap-exact-row-replay-20261202/plan.md`
- `1fcf919bc9a5a121c4ee97ea1f1871b4f108d185e9fdcaa5d1f0c24256ade80a`  `cache/research/proposal-all-tests-sol62-20261130/b0-bootstrap-exact-row-software-01/red.txt`
- `88849488926aeaf8ed5d7b5b24ba1d126bc124dc53a2f3b5a6bf21b96bcaeee6`  `cache/research/proposal-all-tests-sol62-20261130/b0-bootstrap-exact-row-software-01/red.xml`
- `4355a46b19d348dc2f57c046f8ef63d4538ebb936000f3c9ee954a27460dd865`  `cache/research/proposal-all-tests-sol62-20261130/b0-bootstrap-exact-row-software-01/red.exit`
- `0f0b2b766420036c0cf5b9d9ed0ee3f0c6fccba788ae1eab9389110e0ee2c97d`  `tests/test_sqlite_bootstrap_exact_row.py`
- `6daf88c45ed1c62836c26085d52b9e388f6e2fc9d451ba8d796defb0386f72d2`  `tests/test_visual_bootstrap_repository.py`
- `e0556227df7643293bf0fd9dc835b0477a3c38a539df7306d55a3ab09078ea0a`  `src/cloud_edge_robot_arm/repositories/event_autonomy/sqlite.py`
- `149950ca17b9e1bac21a05a8f45e9d6f8f8f501ff714ca2ac7c996bb333de927`  `src/cloud_edge_robot_arm/repositories/event_autonomy/memory.py`
- `3e4291d300398dbae41034ae728838eaf38769e65b4f6124c2423041fd3ae306`  `src/cloud_edge_robot_arm/repositories/event_autonomy/protocol.py`
- `6285530f111e810c009b2ff2a8000872445c4deaab88a81d01ed82276621845e`  `src/cloud_edge_robot_arm/repositories/event_autonomy/visual_bootstrap.py`
