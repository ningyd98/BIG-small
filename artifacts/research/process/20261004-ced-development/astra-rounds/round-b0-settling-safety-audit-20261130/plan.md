# B0 初始稳定阶段安全审计修复计划

基线 `0a5058242f4028eef9103ec90fc8f7fb59b2b604`。

## 原始失败

主线程的合成复现全程保持同一碰撞检查对。干净轨迹两种输入均 SUCCESS/SCOPED_NO_VIOLATION。只在步0或119越界时，完整输入返回 SAFETY_VIOLATION，尾段输入仍成功；只在120或121越界时两者均报告违规。实施前保留原复现及输出。

## 冻结口径

pilot_worker 调用 run_visual_episode；后者以当前 backend 步作为 start_step 注册采样并发布 physical-evidence/outcome。_audit_ced_case 先经 _trace 核对从0到终态的身份、连续性及每步全套碰撞检查对，却只转换 raw[start:] 和核对尾部结论。evaluate_evidence 全序列计算安全，仅从 evaluation_start_step 起算抬升、保持及放置。test_lift_baseline_uses_settled_step_but_safety_covers_initial_settling 明确这一合同。没有发现 settling 安全豁免。

## 最小修改

仅调整 _audit_ced_case 的物理证据读回及对应测试。沿原 _trace、reset、actuator 和 start 校验，将完整 raw 转样本一次。按真实发布的步号及完整序列精确匹配历史尾段或完整序列，两种形状都须逐项重建证据与各自原 outcome 的摘要，保留历史发布身份；不得尝试宽松匹配、截短或覆盖原文件。另用完整样本和原 start 计算审计结论。前缀不完整、PARTIAL 或发布矛盾均停止独立认证。

## 违规记账

完整原始证据确证 VIOLATION 时保留违规及事件，独立成功为假。历史 tail 如发布成功/无违规，与全程冲突应标明历史审计失败，禁止进入获准 B0 选择；报告同时记录已知违规，不能降格为未知，也不能篡改原始行以过校验。双向一致且原行本已失败的已知违规按原接口计入 safety_violation=True、success=False。核验上层聚合保留所有分配病例；不能因拒绝剔除病例重新选择周期。

## 最少验证

先核对输入 SHA。将干净、0/119/120/121 单越界、前缀缺行和缺检查对、尾/全发布、摘要矛盾、干净前缀高位不贡献抬升纳入参数化测试。通过 _audit_ced_case 所用物理读回路径检查独立结果及历史冲突；保留原 _trace 对不完整碰撞范围的拒绝。运行 tests/test_ced_initial_freeze.py 与 tests/test_rgbd_trajectory_dataset.py；公开读回失败不得通过绕过角色或 wire 绑定来修正。

## 已有真实原件

可直接在本地读取 t8-real-raw-development/assignment.json、attempt-1/attempt.json 和 physical-observations.json，经 protocol_evidence._trace(attempt_dir, assignment, header) 校验 reset0 至 terminal5367，使用 sample_physical_observation 和 evaluate_evidence 在同一真实序列比较完整/尾部、固定基线120；记录本次真实冷读结果。该开发恢复轨迹只验证共用读回和全程计分，不能用于 B0 角色、分配、wire 或 _audit_ced_case 整例认证。未确认存在满足全部绑定的真实 B0 selection 案例。不得将开发档改装成 B0 案例。

## 实施与验收边界

修改前复核 freeze_evidence.py 的未启动付费 runner 来源 pin。如改变即保留历史 pin 和单次额度，列出需单独版本化重绑定的入口；本轮不得更新已封存计划或启动 runner。零新增物理步、设备、模型、远程及正式运行。出现独立新根因或原合同另有豁免时暂停并报告。

## 输入 SHA256

- `src/cloud_edge_robot_arm/research/freeze_evidence.py`  `ee543ff842fda61ad28cb07024a698f8f8e3ed0b2abaf2b3a54541a17a4627d7`
- `src/cloud_edge_robot_arm/research/pilot_worker.py`  `b471d9e50ac7dd8033b4084085fa0ae3cc8292904d891fc6342db17af8cba612`
- `src/cloud_edge_robot_arm/research/protocol_evidence.py`  `aba69e8815a9e4873b6cd5b1a8fffe1cdc8c3a5004b9f498559ea6a5cada9154`
- `src/cloud_edge_robot_arm/vision/execution.py`  `3200406ed37d3b45ec094ed65cb9ea2f871de682dd7e5d889f057d2a41878d31`
- `src/cloud_edge_robot_arm/simulation/mujoco/episode_evaluator.py`  `a0b5891a70752400dcf0dea0cbe837476114148000b9eb345c27fe468860af50`
- `tests/test_rgbd_trajectory_dataset.py`  `76dab8eaad6acbe9d4be90a9012cb67840552ee5e0065298abc6c32f3ccb77e6`
- `tests/test_ced_initial_freeze.py`  `a5873c1f01440f7724dbbcf780fb6c9c57b32972f96e684df74ceceedc3a72b5`
- `artifacts/research/process/20261004-ced-development/t8-real-raw-development/assignment.json`  `005219649a30ba5df0eb5a6b79caee881a91c1b712afd90fdfec55204c5cd9b0`
- `artifacts/research/process/20261004-ced-development/t8-real-raw-development/attempt-1/attempt.json`  `b5c807036cea159e00c81b7c0161ab5f3fbb7537059308da695987e4d0469408`
- `artifacts/research/process/20261004-ced-development/t8-real-raw-development/attempt-1/physical-observations.json`  `737e1d4408b742c01238deea68f08d12d0bbefad0ca782957d2cb3fc613ed1e8`
- `artifacts/research/process/20261004-ced-development/t8-real-raw-development/report.md`  `079d2020bfc216b1db7860c968c09455e26ff804d12f8c07e7780d4b1a12f7a3`
