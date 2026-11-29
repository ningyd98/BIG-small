# B0 settling 审计变更后的探针来源重绑定

开发基线 `e9115f17a66c7a256554f0631ee7d65b7ce91a24`。实际输出路径已核对为空缺。旧 reader SHA256 为 `ee543ff842fda61ad28cb07024a698f8f8e3ed0b2abaf2b3a54541a17a4627d7`，新值为 `8d47b59f52ff510adbe6190c37f6c04aa2b21593590b71b175f9f7dd2052cc51`。

1. 核对父计划 SHA、两版 reader SHA 和13个输入。旧计划的源码预检将拒绝新 reader；唯一来源变化是已封存的 settling 审计。逐字节比较原模块顶层声明，允许新增 _verified_ced_physical_outcome 及修改 _audit_ced_case；其他声明、导入及模块级代码必须一致。

2. 实施时可在新计划同目录放置与父版本 SHA 相同的 probe_scope.py、run_paid_probe.py，使用独立无网络进程且禁写 pyc。只加载本目录的 probe_scope.py 并调用 preflight_inputs()，断言 PLAN_PATH 是本计划、MAX_SENDS=4；不加载 paid runner，不调用 SendFence，不读取服务配置库或凭据。旧计划和脚本原件保留。

3. 逐件检查历史清单47件的原路径、长度和 SHA；断言原角色、供应商身份和设置来自同一冻结报告，480 个 NOT_EXECUTED、零请求、原分配散列匹配。只输出摘要。再次以 lexists 检查真实输出不存在，包括悬空链接；任一不合立即停止。

4. 单组原路径 current-source-01、原公共名义探针锁及 EGL 锁、1 cold + 3 warm、零重试和先预留再发送均沿用。执行前仍须用户另行明确授权向原付费云发送模拟双图；本轮仅离线预检，不占用锁与额度。软件检查通过只能登记未启动入口。

## 输入 SHA256

- `artifacts/research/process/20261004-ced-development/astra-rounds/round-b0-current-role-probe-20261126/run_registered_probe.py`  `4249dbd57d8f053e756d5ec0c286d20e08f40624f0e97bb31ebe6dd99334f3f6`
- `artifacts/research/process/20261004-ced-development/astra-rounds/round-b0-current-wire-role-preflight-20261126/b0-preflight.public.json`  `7279e99da619c6a4b3f4c72882f5846b67475941313c5198de878b3d1d529baf`
- `artifacts/research/process/20261004-ced-development/astra-rounds/round-b0-current-wire-role-preflight-20261126/plan.json`  `33e01fbfe19d60868bbcf0e8fc1bf594e7c34c9a59807d9d78d330357e15b9fd`
- `artifacts/research/process/20261004-ced-development/astra-rounds/round-p1-development-readiness-20261119/b0/nominal-role-probe-manifest.json`  `be308d48b2825a6706b9049bd5f818454e164a0111e9712526175e51f86c7ab0`
- `configs/research/ced_roles.yaml`  `a8c21a58b28d7850e5d577027409e4e1db18be659219f33c2ed029fc06479e47`
- `scripts/probe_rgbd_model.py`  `a6d8f61e6c278a2b06ae9a6abdcbb9d17dcee73666aa6735ee6ad0a6653dab94`
- `scripts/probe_rgbd_roles.py`  `36343558606df726e44301822b698e6c7213ad6f3bee1bfdba34ba72d29ad64a`
- `src/cloud_edge_robot_arm/model_control/service.py`  `4dfcc62648f5ed3c4096907621429dcd1f7879662d9ad0fa14060d05c1f5550e`
- `src/cloud_edge_robot_arm/research/freeze_evidence.py`  `8d47b59f52ff510adbe6190c37f6c04aa2b21593590b71b175f9f7dd2052cc51`
- `src/cloud_edge_robot_arm/vision/capture.py`  `12424f34802d1b08c32624c423e3f113760b26ad6302736df17e968b9216e5a7`
- `src/cloud_edge_robot_arm/vision/model_resolver.py`  `e75a94929529a4537a980e33fa4645285baee85aaec0b5597b426c347cd41e04`
- `src/cloud_edge_robot_arm/vision/planner.py`  `9b3146ba19ee01f55b7eb45d9d7e5cd6384d009695679a377e04a034fddb6781`
- `src/cloud_edge_robot_arm/vision/role_models.py`  `cfc28c29856be9cedcb0b8ca626d6e51e83cec8eaf2c0f637a03b71f757b81bf`
- `artifacts/research/process/20261004-ced-development/astra-rounds/round-b0-probe-reader-rebinding-20261126/plan.json`  `716e98c71022e2d63b6905a29484f1128c37629432ee80df05626c02c91fbc66`
- `artifacts/research/process/20261004-ced-development/astra-rounds/round-b0-probe-reader-rebinding-20261126/probe_scope.py`  `c0c58522f19b919c64ced572408f8897b0c49a273898e4c8c330dbb8b0aee301`
- `artifacts/research/process/20261004-ced-development/astra-rounds/round-b0-probe-reader-rebinding-20261126/run_paid_probe.py`  `e477fd1a39ca12222cc12db6d36a1b3a3181da23475bcfe384de21280d85163f`
- `artifacts/research/process/20261004-ced-development/astra-rounds/round-b0-settling-safety-audit-20261130/development-readback.json`  `8bf640b87df22f7f2dfeebb58d49cea68d720ac9c0f555b54e4cf46799ede911`
- `artifacts/research/process/20261004-ced-development/astra-rounds/round-b0-settling-safety-audit-20261130/step-report.md`  `f06392005e7ee46115ae43830bad3a5eedeae029955c9a3916d686fa994849a7`
