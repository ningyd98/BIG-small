# B0 软件 GREEN 显式节点恢复计划

gpt-6.2-astra · 2026-12-02

## 验证范围错误

RED 为11失败/11通过/6跳过。首个 GREEN 使用整个 tests/test_rgbd_runtime_control.py，收进 test_capture_works_without_model，其 FastAPI TestClient 能提交 MUJOCO/CAPTURE_ONLY。该节点的视觉模型被 monkeypatch 禁止，但 native 初始化/采集已超出本轮范围。操作者按精确 argv 停止该进程；green.exit=143，green.txt 仅进度符号，未产终态 JUnit。不得算为整套 GREEN，也不得由 tmp_path 已建断言实际提交了作业。历史 API 指模型外部网络，与可能的 TestClient 进程内路由请求区别记录。

## 现场只读证据

当前被中止批次的实际节点目录 green-tmp/test_capture_works_without_mod0 存在且为空，没有该节点指定的 runtime.db 或 artifacts。只读检查 green-tmp 下普通路径的24个 SQLite 文件，分别列哈希；含 simulation_jobs 的库均在 test_active_check_* 的合成 fixture 目录，不能归到捕获测试。原测试用 monkeypatch 明确令 SIMULATION_RUNTIME_DB 指向该节点 tmp_path/runtime.db；应依据进程归属及路径再检查关停时原发表的日志、单测临时库/残留 sidecar，若后续发现相关真实来源，用 mode=ro 读取 job、event、attempt、artifact、step/时钟，先检查 WAL 完整性，禁止对原数据写入或checkpoint。缺文件不能证明发生了 native 调用或零步；分类为收集/进入节点、提交、领取、初始化、reset、取帧、实际积分，各级须独立证据。源码的 capture_simulated_observation 正常链为 initialize/reset/get_sensor_frame/shutdown，没有显式 step；源码路径也不是现场执行证据。若无对应直接数据，登记“未发现目标 runtime.db，未证实启动或积分，确切步数未知”。保留原143、RED、补丁和已有双 SQLite 实测，不重演现场。

## 恢复与权限

本轮只允许验证选择/诊断产物。保持三个已修改产品文件的 SHA 和两个新测试文件 SHA，恢复前后核对，不改产品或测试意图。父轮已授权的新测试与父轮软件夹具测量可独立继续；复用已有 measure-green.json 及 exit 0，避免重复开销。若正在执行独立离线节点，等其真实结果，复用可逐项对齐的原回执。保持现有禁付费、禁硬件环境，禁启动 API 服务、MuJoCo、Isaac、物理步、GPU renderer、任何模型或外部网络。禁止重跑中止节点。该产品修复目标只需本地软件测试。

## 显式允许列表与验证

使用 JSON 中 listed_nodeids 的正向 argv；每项为精确 path::function，参数化仅允许该函数既有 fixture 组合。先静态核对函数与 fixture 链，再只对该列表作 collection 核对；命令不得带文件级选择、目录、通配、-k 或“全模块减一个”。不得启动 test_capture_works_without_model，亦不纳入其他服务层测试。检查已允许节点使用固定值、合成线程、SQLite/Memory 软件源，无模型/原生后端。必要时在专用 pytest 子进程加 fail-closed 断言，阻止模拟工厂/后台后端初始化和外网，不通过替换被测业务逻辑使测试通过。若 parent plan 另要求特定 local-time 回归，为该独立软件验证先静查并冻结其精确 nodeid 与 SHA；不得借此恢复混合整文件。记录实际 argv、收集数、预期参数化 skip 的具体原因、退出码/JUnit 和软件 fixture/baseline 比较；新异常保留，另轮处理。

## 验收

原143保持中止结论；按实际证据报告可能的 native 初始化/reset/积分，不推论成收费调用或硬件实验。独立新 GREEN 所有必需软件测试完成、无计划外失败/跳过、源码 SHA 与已审补丁一致，才可声明新软件验证通过；旧试次、历史计量与正式研究结论不变。仅此次验证配方修正，未重新授权原生、付费或 B0。

## 允许节点

- `tests/test_b0_active_snapshot.py::test_active_check_reads_two_validated_bootstrap_snapshots`
- `tests/test_b0_active_snapshot.py::test_active_check_rejects_terminal_state_committed_during_roles`
- `tests/test_b0_active_snapshot.py::test_active_check_reads_adoption_committed_during_role_validation`
- `tests/test_b0_active_snapshot.py::test_active_check_revalidates_full_snapshot_after_roles`
- `tests/test_b0_active_snapshot.py::test_active_check_still_rejects_a_verification_deadline_during_roles`
- `tests/test_b0_wait_accounting.py::test_wait_clock_uses_completed_steps`
- `tests/test_b0_wait_accounting.py::test_wait_clock_retries_only_unfinished_wall_debt`
- `tests/test_b0_wait_accounting.py::test_invalid_wait_counter_is_never_used_for_accounting`
- `tests/test_b0_wait_accounting.py::test_counter_read_error_preserves_the_original_wait_error`
- `tests/test_b0_wait_accounting.py::test_existing_wait_clock_without_counter_keeps_return_contract`
- `tests/test_rgbd_runtime_control.py::test_cancelled_or_timed_out_response_cannot_dispatch`
- `tests/test_rgbd_runtime_control.py::test_model_deadline_does_not_wait_for_uncooperative_request`
- `tests/test_rgbd_runtime_control.py::test_model_exception_and_success_are_preserved`
- `tests/test_visual_worker_runtime.py::test_runtime_joins_real_attempt_and_original_deadlines_before_any_effect`
- `tests/test_visual_worker_runtime.py::test_restart_cannot_repeat_or_complete_lost_pending_capture`
- `tests/test_visual_worker_runtime.py::test_cancel_between_claim_and_actual_return_rejects_receipt_without_replay`
- `tests/test_visual_worker_runtime.py::test_source_drift_after_request_claim_rejects_completion`
- `tests/test_visual_worker_runtime.py::test_hard_stop_prevents_allocating_any_capture`
- `tests/test_visual_worker_runtime.py::test_root_source_inventory_must_include_exact_role_sources`

## 输入 SHA256

- `afa2f8c3211c5f294c4e9c117bc8ee76506e10087160627100bc11b2c396beec`  `AGENTS.md`
- `addefeefb9f627ebc2e4be46e466eb7bf7d8bcb7bdcd7be5b0c7b7b1afddf37b`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-active-snapshot-wait-accounting-20261202/plan.json`
- `9f88638690f36343b5c044e86e4f027adc38226d6fc3b54c944545d93c7077a8`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-active-snapshot-wait-accounting-20261202/measure_source_check.py`
- `9d9b18720961e9b4689fd763b85e7b6f36160ccd3a8a1c9ddc5103bb0f66c396`  `cache/research/proposal-all-tests-sol62-20261130/b0-active-snapshot-wait-accounting-01/green.exit`
- `b19804db6b3c43caed3823b5950eddc48ce52fea5deb5fad0e13edfe89f3883f`  `cache/research/proposal-all-tests-sol62-20261130/b0-active-snapshot-wait-accounting-01/green.txt`
- `4355a46b19d348dc2f57c046f8ef63d4538ebb936000f3c9ee954a27460dd865`  `cache/research/proposal-all-tests-sol62-20261130/b0-active-snapshot-wait-accounting-01/red.exit`
- `3f1d71d9492842a0eb5d2b2ed40687b488fdc2c1ae79d40d1dc7cb9568542436`  `cache/research/proposal-all-tests-sol62-20261130/b0-active-snapshot-wait-accounting-01/red.txt`
- `380889fe955991d88395f1a71d9a34b8e167c119990a5124f342fb8f5a2b400c`  `cache/research/proposal-all-tests-sol62-20261130/b0-active-snapshot-wait-accounting-01/red.junit.xml`
- `9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa`  `cache/research/proposal-all-tests-sol62-20261130/b0-active-snapshot-wait-accounting-01/measure-red.exit`
- `0edbaa4bf17ba5ad0ece783414db202d716c1a221343e76efe99a88002846a7d`  `cache/research/proposal-all-tests-sol62-20261130/b0-active-snapshot-wait-accounting-01/measure-red.json`
- `9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa`  `cache/research/proposal-all-tests-sol62-20261130/b0-active-snapshot-wait-accounting-01/measure-green.exit`
- `9052f927904971ee95dd43b606ff98774dec0490426b6abd2b10822da1ba74c1`  `cache/research/proposal-all-tests-sol62-20261130/b0-active-snapshot-wait-accounting-01/measure-green.json`
- `01099e0a6199fe2dca1fa15a5c0af5f63e1daaee3b9c992314ea80f5a789c428`  `tests/test_b0_active_snapshot.py`
- `7058a01a9e3c80210b7dd0eb891c41793eedc9a141a774b282446ef40853b3a5`  `tests/test_b0_wait_accounting.py`
- `3f4bda8fd4168af6434c18041940c7ef01ab892ae76d84b1cc6ead49fa327020`  `tests/test_rgbd_runtime_control.py`
- `e2c0e9db9aec5426997bd2c615f1838c7625452446e8400319cc266269987de7`  `tests/test_visual_worker_runtime.py`
- `6743085ad0c20cbadc5c41992b6437d3bec0db2b30f4b2a7a393f41db442013b`  `tests/test_phase11_1_simulation_runtime.py`
- `3926212b616503724ce59d548ab67d69454808548eb381f491d33580e7a555e9`  `src/cloud_edge_robot_arm/vision/execution.py`
- `abe6f84ff6dcfacc3ae36168db178e5819e7deb76a234b2feba41bef2b455ed4`  `src/cloud_edge_robot_arm/research/clock.py`
- `77ceeecfe3b3133c5ec36bbc3a7b60ad53b24cd35ced2cbdd8cce26b6d565c80`  `src/cloud_edge_robot_arm/vision/worker_runtime.py`
- `1821a8a6af37e22e488a09fc2251cac7a09cba3de755d32ebb62e3a932ece0a7`  `src/cloud_edge_robot_arm/simulation_workbench/service.py`
- `65fc357b187eb621a928c3e610fe57c1bcf4696729cb082e331aad90d5637edd`  `src/cloud_edge_robot_arm/simulation_runtime/worker.py`
- `f8121afbed70cb1ed8fa182c0b5595c54e12b88989c591878ac9987d8fe7ec7b`  `src/cloud_edge_robot_arm/vision/capture.py`
- `498efa2b2947d70cce8e311aa57a77fbcb50a978db592f44cba8d0ac2f5aa7e0`  `src/cloud_edge_robot_arm/simulation/mujoco/backend.py`
- `388a1924253aee097296c0dcd243e60d26beccf9644b7c2dd7bcdc40fc5b74cb`  `cache/research/proposal-all-tests-sol62-20261130/b0-active-snapshot-wait-accounting-01/green-tmp/test_active_check_reads_adopti0/jobs.db`
- `e00ce127be8fdeceda182dd0428e34562406592fc404acca27900b2a04266beb`  `cache/research/proposal-all-tests-sol62-20261130/b0-active-snapshot-wait-accounting-01/green-tmp/test_active_check_reads_adopti1/events.db`
- `ae38ed3b429e7d2d40243841232a948fa8f10c0005adf76994818cbe73eb4d76`  `cache/research/proposal-all-tests-sol62-20261130/b0-active-snapshot-wait-accounting-01/green-tmp/test_active_check_reads_adopti1/jobs.db`
- `2abaf862a07501c201bce5d2a91c8133c77f4f2751971dc7788d533a35a9ddd2`  `cache/research/proposal-all-tests-sol62-20261130/b0-active-snapshot-wait-accounting-01/green-tmp/test_active_check_reads_two_va0/jobs.db`
- `1c76adea32e1bd58e0b65e0c12644a706e20ccc4d87028d4b9a8335d05e00941`  `cache/research/proposal-all-tests-sol62-20261130/b0-active-snapshot-wait-accounting-01/green-tmp/test_active_check_reads_two_va1/events.db`
- `fbc0ff1a992ea9bc145435dd4065b1318caf6d588d1990e1f399a491801e8967`  `cache/research/proposal-all-tests-sol62-20261130/b0-active-snapshot-wait-accounting-01/green-tmp/test_active_check_reads_two_va1/jobs.db`
- `d58ca59baaab6500877edd214b1d7c23c2665b7f2dad4114a51ab5f94e575e88`  `cache/research/proposal-all-tests-sol62-20261130/b0-active-snapshot-wait-accounting-01/green-tmp/test_active_check_rejects_term0/jobs.db`
- `6eee593950b86c919f315a7cc13600e2a90f58b3453f494981452fd6d2fabb79`  `cache/research/proposal-all-tests-sol62-20261130/b0-active-snapshot-wait-accounting-01/green-tmp/test_active_check_rejects_term1/jobs.db`
- `254fa2611640a125c1da03c51541a981eb59300606aa16aa56a688f8e9194510`  `cache/research/proposal-all-tests-sol62-20261130/b0-active-snapshot-wait-accounting-01/green-tmp/test_active_check_rejects_term2/events.db`
- `1daf61ffebe19d1ade31a826ba863182d3d8ec4bc899fc70dc528e45d0c35ba8`  `cache/research/proposal-all-tests-sol62-20261130/b0-active-snapshot-wait-accounting-01/green-tmp/test_active_check_rejects_term2/jobs.db`
- `1beb77c453e8faac0c43329b53b977909c5b468b96cc2ebaba523cbf613b9379`  `cache/research/proposal-all-tests-sol62-20261130/b0-active-snapshot-wait-accounting-01/green-tmp/test_active_check_rejects_term3/events.db`
- `eb1650f7df2f9a35edb2dcf0ddf014304918e086c10f217d698f989f9ef716f3`  `cache/research/proposal-all-tests-sol62-20261130/b0-active-snapshot-wait-accounting-01/green-tmp/test_active_check_rejects_term3/jobs.db`
- `902cbec2739a1c1351cd5b37f1913d34af91a2b0135c9d84ef2a47478f5d6d69`  `cache/research/proposal-all-tests-sol62-20261130/b0-active-snapshot-wait-accounting-01/green-tmp/test_active_check_revalidates_0/jobs.db`
- `4c4c693f59366a6075044cca3c89d71911cd1431a3ef0894c80659113ffe82e7`  `cache/research/proposal-all-tests-sol62-20261130/b0-active-snapshot-wait-accounting-01/green-tmp/test_active_check_revalidates_1/jobs.db`
- `8fac08b3871eadc3560b43fb85f2e6b59b94a4547be33d1250ebaddafc057637`  `cache/research/proposal-all-tests-sol62-20261130/b0-active-snapshot-wait-accounting-01/green-tmp/test_active_check_revalidates_2/jobs.db`
- `7193dab36bab50c667296398108afc8bd09447cb44d890cd3542a30432f620d1`  `cache/research/proposal-all-tests-sol62-20261130/b0-active-snapshot-wait-accounting-01/green-tmp/test_active_check_revalidates_3/events.db`
- `aa7ceca1d148ea5c702e4da06e522192da401b2f6c74b3e0e0afbde582b89a7f`  `cache/research/proposal-all-tests-sol62-20261130/b0-active-snapshot-wait-accounting-01/green-tmp/test_active_check_revalidates_3/jobs.db`
- `94a0428e08b5f256c9d7370626d455c824513a7818e7c8f6949cbee0ed91b27d`  `cache/research/proposal-all-tests-sol62-20261130/b0-active-snapshot-wait-accounting-01/green-tmp/test_active_check_revalidates_4/events.db`
- `225a224290e166e98df5b857591e9e2a0dc77edaf331215189938f3f9226cc11`  `cache/research/proposal-all-tests-sol62-20261130/b0-active-snapshot-wait-accounting-01/green-tmp/test_active_check_revalidates_4/jobs.db`
- `986f2b4c7d37cd63f0b19c9523fab8ad33b1272ebc89da4396a80ff64a87603f`  `cache/research/proposal-all-tests-sol62-20261130/b0-active-snapshot-wait-accounting-01/green-tmp/test_active_check_revalidates_5/events.db`
- `c85e81c46b5aa89a6060cec22a24406a0efc0af4ef7d10a39446f08941c1f31a`  `cache/research/proposal-all-tests-sol62-20261130/b0-active-snapshot-wait-accounting-01/green-tmp/test_active_check_revalidates_5/jobs.db`
- `aac87d59836c90d5e14e4f0e990775269c580d24998a819e4f85ca8ffc31a018`  `cache/research/proposal-all-tests-sol62-20261130/b0-active-snapshot-wait-accounting-01/green-tmp/test_active_check_still_reject0/jobs.db`
- `6ce250d84ab8adfab21266ce9c3238cbaf2c88ed3d4d54f2c730751139769f12`  `cache/research/proposal-all-tests-sol62-20261130/b0-active-snapshot-wait-accounting-01/green-tmp/test_active_check_still_reject1/events.db`
- `e942c6c13afee84b64e2a7be47cfe1194380e67c6236f79a7139433bb299da75`  `cache/research/proposal-all-tests-sol62-20261130/b0-active-snapshot-wait-accounting-01/green-tmp/test_active_check_still_reject1/jobs.db`
