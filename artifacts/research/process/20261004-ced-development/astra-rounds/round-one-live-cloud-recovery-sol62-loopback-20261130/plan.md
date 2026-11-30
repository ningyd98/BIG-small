# 回环 HTTP 开发测试环境复验计划

gpt-6.2-astra，2026-11-30。

受限沙箱中开发测试套件有一项无法建立本机回环 HTTP 监听。

verification-pytest.txt 记录 tests/test_visual_supervision.py:105 调用 HTTPServer(("127.0.0.1", 0), Handler)，在 socket.AF_INET/SOCK_STREAM 创建时 PermissionError [Errno 1] Operation not permitted，1 failed, 119 passed in 15.14s。

故障在创建本地监听 socket 时发生。测试自己的 Handler 提供固定的软件回复，项目适配器只向其本机临时端口发送请求。待通过同套件的宿主复验确认环境归因。

## 范围与前提

阶段交付允许更新 docs/plan.md 的当前云端模型行至 gpt-6.2-sol，将其中 11 月 17 日读取的 6.1 配置标为历史；在 docs/research/process/phase_progress.md 追加简短阶段摘要及本次独立证据链接。保持正式研究验收要求。

仅允许将上一轮原始 pytest 选择与参数原样执行一次，获取允许 IPv4 本机 loopback 的沙箱提升。允许写本轮目录中的 pytest 完整日志、返回码及简短步骤/阶段报告。禁止本轮修改产品、测试、环境配置、履行新的在线模型推理或重新运行机器人。

- 复核上述文件 SHA 与当前源码。按执行记录恢复上次 pytest 原命令与测试顺序，预期 120 项。使用原 .venv/bin/python、原 cwd；保证测试本身使用 127.0.0.1、本地 fixture/模拟传输。
- 通过工具请求精确的 sandbox_permissions=require_escalated，并说明原因是测试需创建本机回环 HTTP 监听。授权后只执行该范围。

## 实施与验收

- [ ] 保留原始失败日志。在本轮目录新建文件记录原样 pytest 命令、当前版次和返回码。
- [ ] 将上一轮同一 pytest 套件在获准环境运行一次，完整保存输出，不跳过失败项。
- [ ] 核对指定回环测试通过及总数 120，无新增失败；按既有路径汇报、提交。新的失败按下一轮 Astra 程序处理。

- 开发验证以返回码 0 且 120 passed 为准。审批拒绝或不同结果应实报。
- 同一回合的云端真实回复、当地复核拒绝与独立终态由上轮原件证明。本轮仅补环境复验，不新增正式研究或物理证据。

## 输入 SHA256

| 路径 | SHA256 |
|---|---|
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-one-live-cloud-recovery-sol62-reply-20261130/verification-pytest.txt` | `da4910a2d6e3c30d6e982ccc5972d61b55ead7c261ff5073f057977b2911ec06` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-one-live-cloud-recovery-sol62-reply-20261130/plan.json` | `a0afff1b7a011f987798c4af0e56231f5d76ecf7188e92b30159bc439952af70` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-one-live-cloud-recovery-sol62-reply-20261130/live/result.json` | `3d6361beeb10e66fe38d1fa8692a6cf47007bc9b1955f0ec874d39f096560d06` |
| `AGENTS.md` | `afa2f8c3211c5f294c4e9c117bc8ee76506e10087160627100bc11b2c396beec` |
| `tests/test_visual_supervision.py` | `fd809404fd8d21f96b298c0268af52ce05f4345920bc43c30b0d1d519e0dd70a` |
| `tests/test_openai_sol_visual_migration.py` | `a801f38d15e4b340d77101d2ed5b97e0d431100b7fab48e25e2517133aa0abb6` |
| `tests/test_sol_evidence_reader.py` | `46d32af18c6c4d68d14203920f01a8f713dd579461bf304b18d3a3f43c2a5bf8` |
| `tests/test_rgbd_role_models.py` | `07a3ca1d8f0d9340cf7828817d474e08e07fd1196ba5cf7a90be91fc83619a9c` |
| `tests/test_model_control_rgbd_snapshot.py` | `18083c99f0368229644a0a418ab687a1c14af06bd4bdc71362e2ff379681cfed` |
| `src/cloud_edge_robot_arm/vision/planner.py` | `5053232556f66f4e9f0eb85aa8c26ddfc8638a4cf05b2f104ee568ac55448977` |
| `src/cloud_edge_robot_arm/vision/supervision.py` | `0f2d9343b4e69305af14072b78ce54e3f088212a8de85e2f9ec65998a015de61` |
| `docs/plan.md` | `c6626d5e00e2805ac5447b59559f35d9af59ee802258b25b0a83a9a5c0112055` |
| `docs/research/process/phase_progress.md` | `b8b30a8ea368bddd0d53d9253acc0a268b29d64124bc5f9c11b1297941ddf6d2` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-one-live-cloud-recovery-sol62-reply-20261130/independent-verification.json` | `98d64222033e92ba66ae87abd8bbd27dc0672000a976ff20409b42e9951b1e27` |
