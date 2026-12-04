# Workbench 显式 v4 原始图实施计划

冻结研发提交 `3cee91ba18b9e894182caa6e9d50c22e4e33b74e`。

## 来源与边界

0522 是真实付费 Workbench 来源，v3 保持 terminal_snapshot_mismatch。0523 是 SOFTWARE_ONLY、独立 v1 转换 COMPLETE；两者均缺本版当场冻结的终态读时界和明确 v4 登记，不可事后组合、升级或写回。冻结提交中 recorder._on_boundary 已保存 PHYSICS END 的完整 result.physics_state、控制与区间；_record_frame 已从当次 CAPTURE 参数记录 physics_state 摘要和真实相机各 pass。build_envelope 已读一次真实 current_physics_observation。

## 最小生产源

新增显式 opt-in 的独立 raw_episode_v4/manifest.json 与终态扩展记录，引用同一封存 root 的 v3 原始文件；注册时冻结版本、source kind、源码、reset、model/asset/config 及 expected generation。仅在 setup 分配标识；复用既有 _safe_stop_with_evidence 和真实 TERMINATION，不在停机前采样、散列、写盘、加锁或运行新检查，保持普通入口拒绝 v1 requested 的保护。用最后一个已记录 PHYSICS END 完整载荷作 integration_anchor，明确它的观察时刻；不可改名为 stop 前即时采样。stop 真返回后才可记一次 outcome、scope/父 ID/序与原返回状态；异常或写证失败保持原返回/异常语义，留 GAP。封存时围住原 build_envelope 唯一已有终态读取，记录单调/UTC 时钟对、episode/step、operation/command cursors 前后及真实 post 全载荷哈希，沿用同一对象作原 envelope 终态，禁止再读一帧或再积分。默认 v3 不动时序或序号；v4 新时钟元数据独立命名空间，不能为记时插入旧 v3 record sequence。 冻结 backend._operation_result 已为 COMMAND END 调用 current_physics_observation，_emit_operation_source 将事件交给 recorder。首选保留这两个真实观测：在已预分配的两个固定槽内仅赋值现有、已脱离可变后端的 event/result.physics_state 引用及原操作 ID；在既有 COMMAND 分派中完成，停机前不定位源、分配记录、复制/散列载荷或做 I/O。若冻结类型不能保证保留引用不会变异，拒绝证书，不得改为同步再采样。flush 后再编码检查。

## schema 与因果证明

严格版本、源域及 closed union：UNCHANGED 必须有完整 ledger、末积分与真实终态全字段同值且无未解释的停机/变更；唯一受支持的 SAFE_STOP_LATCH 必须有完整序列、末积分与真实终态同 episode/step/sim_time、成功返回、唯一真实 TERMINATION、接受 hold_current_joints→emergency_stop，后者包围真实 stop CONTROL，效力边界 n+1 无需存在。预先审计冻结后端所有可写入 physics observation 字段的 API 和 session 所有权，登记从最后积分到终态允许的纯读 acquisition 及指令顺序；禁止新的控制/物理/重置/故障注入/回调写、未跟踪写入者或其他 mutation。对无法证明独占/变更覆盖的来源拒绝 COMPLETE：单靠相同末值不能排除中途改回。由已证明 false→true 推导全量预期 post 并与真实 post 逐字段精确核对。停止前已锁、重复/拒绝、漏 return、读时 cursor 变化或外部写无法封口均不签。 SAFE_STOP_LATCH 强制两个已接受 COMMAND END 的全载荷：hold END 是 hold 执行后、锁存动作前的直接观测，逐字段等于最后积分锚；emergency_stop END 是内部 CONTROL 完成后的直接观测，逐字段等于实际封存终态。用序号/操作 ID/episode/时钟区间证明 hold END 在 emergency BEGIN 前、CONTROL 在其 BEGIN/END 内、两端同 step，无缺件回退。

## 完整性与帧绑定

封包必需 envelope、records、allocation ledger、consistency、artifacts、全部原媒体/源帧、注册及运行源，按名字/长度/hash 重算；同一 source domain 明确取 SOFTWARE_ONLY 或真实 ONLINE_CED。后者额外强制真实 worker-source、独立只读终态 SQLite job/attempt/lease、bootstrap/adoption、角色/源码清单与真实任务资料重建，对齐 job/episode/time/owner。缺任一则失败，不借用 v1。完整 allocation、canonical operation ID 唯一、reset bridge、step/control/command/interval/frames/joins 全序按真实 ID 重建。原子排他封包，无缺文件默认值，不扫描同级目录选择胜者。

## 验证器兼容

将 validate_raw_episode_v3 的公共结构校验提取成内部同源核心，v3 公共入口强制原 sealed v3 规则、返回对象/原因顺序/source_digest 字节完全兼容。v4 公共入口仅接受已解析并验证过严格版本和来源的路径。核心唯三处专门分派：末积分与终态关系、普通 frame 状态选择（原1624）、TERMINAL join 关系和真实边界（原1725）。逐帧以 interval 的时钟双界及捕获来源 hash 定前后，完整落在 hold 之前用积分锚，完整落在 stop 内部 control/command 结束及停机返回之后用真实 post，重叠/无法排序为不足；正常终帧仍须满足原动作结束/物理/终止联合边界，停机前同一步帧不作 TERMINAL。其余校验逐条执行。禁止把 INVALID reasons 删减、替换旧 envelope 或伪造 physics[step]。测试注入与 stop 无关的每一个原校验类别及组合，v3 输出与旧版本同字节，v4 仍拒绝，无隐含版本回退。

## 实施和可执行验证

分两个小提交，先双版本读取/基线差分与负控，再接源端封存。根 .venv/bin/python -m pytest -q tests/test_raw_episode_v3.py tests/test_visual_raw_recorder_v3.py tests/test_terminal_transition_v1.py tests/test_native_completion_originals_v2.py 及新增 tests/test_raw_episode_v4.py。覆盖 normal/stop、同一步前后/交叠帧、改 digest 并一致重封仍有物理篡改、跨源及 SQLite、缺件、重复命令/假 acceptance、遗漏写入、停机异常、封存中断、旧版本未知；先验证 fixture 真触发目标分支。在唯一新隔离无网 MuJoCo 开发槽（独占 renderer、当前源与注册、无外设/云），一次固定默认 120 settle 后正常源记录、真实 stop、零停后步，物理 wall 上限120s、输出≤512MiB、原控制/安全/5s本地和10s云限均保留。用普通 recorder、不启用 v1 双采样，记录停机路径零新增读取；双独立冷读及反例先验收。正常不转换的软件对照必须同批完成。 对两个 COMMAND END 槽增加缺一、互换、伪造 operation_id、脱离后源对象变异、物理载荷哈希全重封后仍不一致的负控；与默认相同源操作对比，断言后端观测调用次数无增加。

## 到新 Workbench 的门

新 v4 来源经软件与无网真模拟验证后，另案登记当前源，确认新 role/source inventory 及必要的真 Sol nominal 资格、三槽资源/锁、权限、唯一新 seed/任务、预注册请求与费用/超时上限、无重试，按真实 Workbench 启动和原硬门取得当次 v4、角色、SQLite 及归档双冷读。环境或源不能闭合则保持 UNKNOWN，严禁将旧合格角色指纹移植。后续 collector/calibration 必须分别显式白名单版本且核完整源及独立标注；本轮不改训练/正式菜单、技能权限、G3 分母、FINAL 或控制策略。图级完整只代表原始证据完整，真实保护放置需要合法新运动权限、真实成功与独立物理/光学证据。

## 输入 SHA256

- `51013cd8a90073efd15da64efbfd41d7cd7b9429780c7577f89c694ff0c63e9a`  `cache/research/proposal-all-tests-sol62-20261130/g3-workbench-live-sol62-capture-2026120522/workbench/paid-once/simulation/phase11_1/runtime/sim-6852882a1cc7/rgbd-attempts/lease-f07b9b682d1f4031/raw_episode_v3/raw-records.json`
- `98549593cc11e5233e1f0a1847f809419fad4f2dc9d75985dafe98472ed407d8`  `cache/research/proposal-all-tests-sol62-20261130/g3-workbench-live-sol62-capture-2026120522/workbench/paid-once/simulation/phase11_1/runtime/sim-6852882a1cc7/rgbd-attempts/lease-f07b9b682d1f4031/raw_episode_v3/raw-artifacts.json`
- `88ef0975bff649c13153f532145b51e66db1f50e97a9cd860ba5ce9d499a5e03`  `cache/research/proposal-all-tests-sol62-20261130/g3-workbench-live-sol62-capture-2026120522/workbench/paid-once/simulation/phase11_1/runtime/sim-6852882a1cc7/rgbd-attempts/lease-f07b9b682d1f4031/raw_episode_v3/raw-envelope.json`
- `5a6169374b989a53e15fb1eb365ac0ad2f4e834b1922861d7507f0711c4f5c92`  `cache/research/proposal-all-tests-sol62-20261130/g3-workbench-live-sol62-capture-2026120522/workbench/paid-once/simulation/phase11_1/runtime/sim-6852882a1cc7/rgbd-attempts/lease-f07b9b682d1f4031/raw_episode_v3/allocation-ledger.json`
- `531bf34d87873ae3dfbaee291ee48fb15a6e430206b2e003a9711e2c6319b1da`  `cache/research/proposal-all-tests-sol62-20261130/g3-workbench-live-sol62-capture-2026120522/workbench/paid-once/simulation/phase11_1/runtime/sim-6852882a1cc7/rgbd-attempts/lease-f07b9b682d1f4031/raw_episode_v3/worker-source.json`
- `c7248c7de43c37d59fb4aed36f9cb25c788e04a1abbc9c4fa9cfb2a27d37b092`  `cache/research/proposal-all-tests-sol62-20261130/g3-workbench-live-sol62-capture-2026120522/workbench/paid-once/simulation/phase11_1/runtime/sim-6852882a1cc7/rgbd-attempts/lease-f07b9b682d1f4031/raw_episode_v3/raw-consistency.json`
- `dbe2c2da57e22278aedb4a8cb4aedd2850663a0900598e6e2ea86ed2a8cf931f`  `cache/research/proposal-all-tests-sol62-20261130/g3-workbench-terminal-latch-2026120523/native/raw/allocation-ledger.json`
- `ae3b94f0d15b3cff03b32a0ad9be877b10f9214bbefa790591a25051be25d56e`  `cache/research/proposal-all-tests-sol62-20261130/g3-workbench-terminal-latch-2026120523/native/raw/raw-artifacts.json`
- `0f40347af44d8a829430f930c6962f025807ec95a99922ced2a89de39dd12357`  `cache/research/proposal-all-tests-sol62-20261130/g3-workbench-terminal-latch-2026120523/native/raw/raw-consistency.json`
- `61a2fef8e6c3cb70edf6ee8a6f6e23106ed8bcff503a02fb9769a051b553ec5c`  `cache/research/proposal-all-tests-sol62-20261130/g3-workbench-terminal-latch-2026120523/native/raw/raw-envelope.json`
- `30fd72df3a84d24f98dcd575973e668ed74bc70949dba627dd3fe6236fe1bc35`  `cache/research/proposal-all-tests-sol62-20261130/g3-workbench-terminal-latch-2026120523/native/raw/raw-records.json`
- `176ed439902b6b5884c5878a92ad674ff01f938e190cd1da06178aa7381cc419`  `cache/research/proposal-all-tests-sol62-20261130/g3-workbench-terminal-latch-2026120523/native/terminal_transition_v1/manifest.json`
- `8b7d2602eb520b509dc4efe75e03b1a1137086d3375c50c7c978a52499805fb0`  `cache/research/proposal-all-tests-sol62-20261130/g3-workbench-terminal-latch-2026120523/native/reset-registration.json`
- `2161fa84ecb63e6decd60146e4d4fd95876d0f0d5b50beec0be9959f80c60192`  `cache/research/proposal-all-tests-sol62-20261130/g3-workbench-terminal-latch-2026120523/readback/verified-a.json`
- `2161fa84ecb63e6decd60146e4d4fd95876d0f0d5b50beec0be9959f80c60192`  `cache/research/proposal-all-tests-sol62-20261130/g3-workbench-terminal-latch-2026120523/readback/verified-b.json`
- `8c3c33d022d8145a92369baf37032c08830e1cf23701c95bbd5383d509696b0c`  `cache/research/proposal-all-tests-sol62-20261130/g3-workbench-live-sol62-capture-2026120522/workbench/paid-once/outcome.json`
- `59939f52026f9ccd6d5916d2a2ae743b66eca4cf8097c395461eccfb38012cbc`  `cache/research/proposal-all-tests-sol62-20261130/g3-workbench-live-sol62-capture-2026120522/workbench/paid-once/capture-only-witness.json`
- `aa6d9b2a8c3dac49c6f8db7ee069c0cc4b1820f81024d1ada4bc591ac405e76b`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-terminal-reject-live-entry-20261205/plan.json`
- `aced9d298929c5abcf6e2df55d891e2fcef53237fca52db2cd326f4b06d2057e`  `3cee91ba18b9e894182caa6e9d50c22e4e33b74e:src/cloud_edge_robot_arm/vision/execution.py`
- `a474b4561b1b83812e566a597e454ac62d40f8188bf0baa263ac4c897fccb158`  `3cee91ba18b9e894182caa6e9d50c22e4e33b74e:src/cloud_edge_robot_arm/vision/raw_recorder_v3.py`
- `6aaeb0b482cab54d97468f28be281cb8f13788199d3140d9e0d0ddc0c8802096`  `3cee91ba18b9e894182caa6e9d50c22e4e33b74e:src/cloud_edge_robot_arm/research/raw_episode_v3.py`
- `756cbe82b4a56aaea71271a0dfba6bcef36734ebe9df29ef8915f4e0ac4fd090`  `3cee91ba18b9e894182caa6e9d50c22e4e33b74e:src/cloud_edge_robot_arm/research/terminal_transition_v1.py`
- `498efa2b2947d70cce8e311aa57a77fbcb50a978db592f44cba8d0ac2f5aa7e0`  `3cee91ba18b9e894182caa6e9d50c22e4e33b74e:src/cloud_edge_robot_arm/simulation/mujoco/backend.py`
- `e4e33ff48dc4092de56f2ae4b7a79a37b6879a596bda22e71e8451d2d2aab9b4`  `3cee91ba18b9e894182caa6e9d50c22e4e33b74e:src/cloud_edge_robot_arm/simulation/mujoco/skill_robot.py`
- `af2220a08225ed4950e408ed691dd3552e70e2ca72f22a9c0a212c903eb9e69f`  `3cee91ba18b9e894182caa6e9d50c22e4e33b74e:src/cloud_edge_robot_arm/research/native_completion_originals.py`
- `84d287c423c8de6eaafa09987445a59d74f81307cccbd5cb6a0c023b65018843`  `3cee91ba18b9e894182caa6e9d50c22e4e33b74e:src/cloud_edge_robot_arm/research/native_geometry_calibration.py`
- `7412d44d0a821b44064302008fec08950c2e8898be44e3a4ac4cd325628374f4`  `3cee91ba18b9e894182caa6e9d50c22e4e33b74e:src/cloud_edge_robot_arm/research/motion_residuals.py`
- `c5a2555670d6ce41348be50f62fcacfaa84ab41c3978236b1548a5d4aa6c5f87`  `3cee91ba18b9e894182caa6e9d50c22e4e33b74e:src/cloud_edge_robot_arm/vision/worker_runtime.py`
- `a41af36f4542dbc88302c604f30aaf6233fb05efb6d6829b93042f56d85cfa64`  `3cee91ba18b9e894182caa6e9d50c22e4e33b74e:tests/test_raw_episode_v3.py`
- `09393fb5dbdfe4079da036cf59bac5bb8e379dae1ac73d7b3a842cd1cdbd6e3a`  `3cee91ba18b9e894182caa6e9d50c22e4e33b74e:tests/test_terminal_transition_v1.py`
- `a871d6a780411ab80c6d71e1ec0e03563e84e04219f0da8025144238b81c27b5`  `3cee91ba18b9e894182caa6e9d50c22e4e33b74e:tests/test_visual_raw_recorder_v3.py`
- `887469c42ea57c096633993c7761ebcd5569dd709665e547e2d3171876f30a62`  `3cee91ba18b9e894182caa6e9d50c22e4e33b74e:tests/test_native_completion_originals_v2.py`
