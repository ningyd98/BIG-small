# v4 变更覆盖与原件封存实施计划

## 审查证据

未提交候选以 3cee91ba18b9e894182caa6e9d50c22e4e33b74e 为基线。原 broad 回归 170 passed，未覆盖以下四种反例。_verify 操作流不见 inject_fault 对模型或目标运动的改变；flush 先改写 base，后在 _publish_raw_v4 比较旧哈希。raw-artifacts 可保留写时 source_inventory 拒绝而当前 verifier 忽略；基于时间的 frame overlap 在设置 INCOMPLETE 后仍拿 pre 做摘要比较。保存各项原始 RED 与复现命令，不能把静态审查当作实跑。

## 变更覆盖与授权

仅此阶段固定 SOFTWARE_ONLY，独占具体 backend 的单一进程与执行线程，预登记 harness / backend / skill / observer / reset / asset 指纹。创建专用 backend 时即登记完整所有权与粘性变更标记，贯穿预热至封存，初始化/基准预热 reset 与 recorder 内唯一被观察的 reset 需分开登记；保持跨 reset 的故障证据，禁止以重新 attach 清零。所有 inject_fault 类型在任何相位进入即记录不可逆 attempted 污染（包括 slip、mass、friction、motion、emergency），改后复原或失败仍拒证。只做审计，不阻止既有命令或安全停机。审查 initialize/reinitialize、reset、shutdown、所有命令及 step/内嵌 control、observer 卸载或替换、execution guard 关闭等生命期；只准冻结顺序，见证期额外调用/跨线程使证据失效；正常关闭只在封存后。未注册写路径例如 _model/_data 引用、第三方回调直接写或外部并发不能靠 epoch 探测。逐项静审冻结专用入口和回调，证明无外部可写别名/未登记 writer；若不能形成可信闭包，输出 INCOMPLETE。无在线授权提升；ONLINE_CED 必须保持 INCOMPLETE。禁止新增 pre-stop 快照、锁、扫描或 I/O，复用原命令 END。源证据随 manifest 封存并由独立 reader 对登记与实际生命周期复核。

## 封存保护

flush 最前端在 mkdir、文件打开、_save_frames 或 ledger 构建之前检查 seal；对 v4 目录要求首次专用独占/不可覆盖，单 writer 排他至提交。已成功发布时优先只返回已缓存的不可变 sealed result 的副本，不向文件系统写入；如内存或来源继续变化，只能另报 post_seal_mutation/覆盖截止游标，禁止将历史结果表述成当前状态合格。原件变动或陌生现有 manifest 必须只读拒绝，不能以覆写修复。为原子发布后更新内存前中断、新 recorder 打开同目录、第二 writer、析构 flush、半封包分别规定拒绝。先独占全新空目的地再写首版，原子排他发布 manifest 最后；并发争用者必须在触碰 base 前退出。保持 v3-only 原行为。正控取全树 bytes/hash/mtime/inode 并监测所有 writer 调用为零；负控 seal 后新操作、变源、删换文件、旧/其他实例重新 flush，即便失败也确保此前完整树零改动。

## 写时拒因与阶段未决

写入前核 raw-artifacts 的 status/reasons、observer_failures 和 source hash 的真实检查。任意写时漂移均不可签，即便后来恢复；持久锁定本次拒绝，不允许同一原槽重试漂白。reader 冷重算旧 v3 一致性与其 raw-consistency，核原 report 的 status、完整有序理由、计数与各文件摘要。UNCHANGED 只能接受原完整无拒绝，SAFE_STOP_LATCH 仅允许原 v3 精确唯一 terminal_snapshot_mismatch，同时仍须完整独立 v4 证据；绝不通过删除拒因建立图。对 acquisition 跨 latch 或不可排序，记录 INCOMPLETE，跳过仅依赖未知侧的状态摘要/状态选择比较，继续执行独立的相机多 pass、时钟、episode、媒体、动作 join 与两侧共有的物理字段核验。明确不匹配两侧任何可能值等可独立证明的篡改仍应 INVALID；组合损坏不能被 overlap 掩盖。

## 可执行验证

在 tests/test_raw_episode_v4.py 新增确定节点 test_v4_fault_restore_is_sticky、test_v4_reflush_preserves_sealed_bytes、test_v4_source_drift_restoration_rejected、test_v4_overlapping_frame_keeps_independent_checks；固定 .venv/bin/python -m pytest -q tests/test_raw_episode_v4.py -k "fault_restore or reflush or drift_restoration or overlapping_frame"。先保存四项 RED，再逐项 GREEN。故障覆盖四种普通变更和 emergency、重复 reset/提前 shutdown、异线程、恢复旧终值、重复或新实例封存；只读冷验临时完全重封的污染证据也须拒。录制前后无额外 backend 观测、命令和物理步。重跑原 170 选择和 v3 基线逐字对照，按原 suite argv 及新测试登记出口。

## 唯一 0524 准入

完成前述审查、全部 RED/GREEN、原件/程序 hash、seccomp/锁、禁云禁实机、注册源、预算和新空目录确认后，才按 native_v4.py 的 workspace output 两个位置参数，在固定隔离环境运行一次 0524，保持原 120 settle、0普通技能、无停后积分、总120s及512MiB 硬上限。令 workspace 指向实际约定的锁/资源根，输出用独立未占用目录，classpath/PYTHONPATH 指向审定候选而非主树；运行前核脚本实际模块来源与批准的初始化/预热/采集顺序。两冷读核验 v4/原 v3、无故障与单 owner、封存截止游标、全部 SHA、三段真实 command/control 及完整前后状态；原生失败封存不补跑，在线和正式消费者另案。

## 输入 SHA256

- `d3541606bc6c45e91b32e1f4be34f1e5836c67ffb70ffb826636b2a1dc041e9a`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-workbench-versioned-original-graph-20261205/plan.json`
- `c733ac16991dd658e978936cb968c90a80405bbd3c44a086ce3079e21594c581`  `/tmp/bigsmall-g3-original-graph.7LKRIA/graph-red.stdout`
- `d8760dfaeaef64f048441aecb781aa26bdcfd1068bb8b6d1baf9ab5063a40718`  `/tmp/bigsmall-g3-original-graph.7LKRIA/graph-regression.stdout`
- `e9b8b90030c5f03b62ee134c7080583ef35933a0ac25cd514909c7fd1530ec53`  `/tmp/bigsmall-g3-original-graph.7LKRIA/graph-regression.xml`
- `79033bad4ee0170282b8ad37afcf5631c3a1c73a0750c9411dd5b1da2bda07b7`  `/tmp/bigsmall-g3-original-graph.7LKRIA/original-v3-baseline.json`
- `325769753be05b1973eca25b0be6318bf7bd4e87b9b94156ce16170b7ee74d36`  `/tmp/bigsmall-g3-original-graph.7LKRIA/native_v4.py`
- `f8867c051049b1e87c1b16231ca613387fe30ecadb878082f51da0791e379813`  `/tmp/bigsmall-g3-original-graph.7LKRIA/read_native_v4.py`
- `498efa2b2947d70cce8e311aa57a77fbcb50a978db592f44cba8d0ac2f5aa7e0`  `/tmp/bigsmall-g3-original-graph.7LKRIA/runtime/src/cloud_edge_robot_arm/simulation/mujoco/backend.py`
- `e4e33ff48dc4092de56f2ae4b7a79a37b6879a596bda22e71e8451d2d2aab9b4`  `/tmp/bigsmall-g3-original-graph.7LKRIA/runtime/src/cloud_edge_robot_arm/simulation/mujoco/skill_robot.py`
- `d68161d430c9d2cdbcf15922ad1ddcdf0d3e6930621182270506256755ca7a58`  `/tmp/bigsmall-g3-original-graph.7LKRIA/runtime/src/cloud_edge_robot_arm/research/raw_episode_v4.py`
- `ff670d06134fc2d92563f01a794d78f0ad9513f5a4072155a968058108e9f964`  `/tmp/bigsmall-g3-original-graph.7LKRIA/runtime/tests/test_raw_episode_v4.py`
- `a134de841b092083cb55621275ccb567b99a0bd2b0a60c91aa5ee32b3eceaebf`  `/tmp/bigsmall-g3-original-graph.7LKRIA/runtime/src/cloud_edge_robot_arm/research/raw_episode_v3.py`
- `eef577b8d707a87113dd7efa909750cb3de17a9e2d2fa84cba73ef12ec707ef5`  `/tmp/bigsmall-g3-original-graph.7LKRIA/runtime/src/cloud_edge_robot_arm/vision/execution.py`
- `dee60a1bcdb464aa4ebe785c05d31cfdb80b673d503866865dd454b3fde0a96b`  `/tmp/bigsmall-g3-original-graph.7LKRIA/runtime/src/cloud_edge_robot_arm/vision/raw_recorder_v3.py`
- `b8d88cc361816464d28b538a25a9a41b2ca896af81df487e8e995908f3d41112`  `/tmp/bigsmall-g3-original-graph.7LKRIA/runtime/tests/test_visual_raw_recorder_v3.py`
