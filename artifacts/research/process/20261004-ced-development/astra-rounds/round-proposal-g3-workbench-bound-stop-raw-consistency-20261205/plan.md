# G3 Workbench 安全停机的 v3 原始证据一致性

## 真实范围

此唯一 Workbench 原件为 5.005086 s Sol 请求、普通八步计划被采用并 BOUND；跟踪 RGB-D 年龄超 5 s 后 SAFE_STOP。原 records 是 120 个物理步、3 次 acquisition、0 action span、2 条保护命令、247 个 interval、0 join。计划中的八个动作没有执行。独立 API result 一致性与 raw-consistency.status=INVALID 分开记录，原 continuous_motion=NOT_CERTIFIED。

## 终态快照

validator 以 physics_step 为键比较第120步 post_state_payload 与 envelope.terminal_state_payload 的完整规范摘要。只读递归比较唯一差异为 /estop_engaged（false→true）。命令1 hold_current_joints、命令2 emergency_stop 位于步120，effective_from_step 均121，没有步121及停机后积分；后者的控制锁存变化与同一步物理采样时点有别。双冷读需从原命令、operational timestamps、terminal 生成点及 envelope 依据追到同一 episode，逐字段核其余状态完全相同；不可推导未采的快照或将有效步121说成已发生。

## 丢失的区间引用

两条命令对应 record_seq 369/372，自己的 interval_id 分别 operation-245/operation-246；它们的 parent_interval_id 均为 unbracketed-operations，247 条实际 intervals 无此 key。raw_recorder_v3.py:495 在 purpose stack 空时使用该值，生成命令记录时沿用 parent；raw_episode_v3.interval_for 对缺 key 报 referenced_interval_missing。按原 schema 检查全部引用类型、主键唯一、命令自有区间、真始末与所属目的，输出逐引用错误表。不能把已有自有 interval 或其他 cohort 的目的区间当 parent。区分两个悬空边与去重后一个 reason。

## 读回方法

同一固定根，两个独立只读进程、私有新输出、禁网/无渲染。验证信任根和输入 SHA，依据 envelope 与 raw-artifacts 中实际列出的路径和摘要逐项重算全部20项；保留原文件/规范 JSON 两种摘要意义，调用冻结 validator 正常入口复现实际理由、counts、source_digest 与 INVALID。第二次独立用字段 diff 和引用图证明两缺陷分别存在，检查 reset/episode/acquisition 绑定、停前后 step 及工作流保护日志；输出证据边、字段路径与未持久化信息，做缺项/交换父边和改字段的小型内存负控，不写现场。若需 SQLite，仅将闭合 DB 连同存在的 WAL/SHM 作一致私有快照并核摘要，读快照；不打开现场库，不查询凭据。

## 下一轮候选与止步

候选一在采集时用源绑定的停前/停后状态和同物理步的有序控制事件显式建模，不放宽旧 validator 的全字段比对；须独立设计兼容 schema 和真正的 stop/无变更/伪造 latch 对照。候选二在发出真实保护动作前进入真实 SAFE_STOP purpose，确保两条命令各有实测、包含其时标的 parent；异常路径仍优先安全停机，若缺证留下不完整。分开证伪后再议实施。保留 BOUND、物理停机和 INVALID 三项原结论，本轮只规划，不修 raw、不试跑、不给正式案例计数。

## 输入 SHA‑256

- `623b7bcb4cce94883c8de9935dfba632e0481f2c28af6735260c888b7a4772d0`  `/tmp/bigsmall-g3-registered-plan.b5IDhp/live/workbench-evidence/paid-once/frame-age.json`
- `22fe671ba7bcff8ab5a171599a003bfcbbedc3fb7b569187aa74b8a020d68e4d`  `/tmp/bigsmall-g3-registered-plan.b5IDhp/live/workbench-evidence/paid-once/outcome.json`
- `5e9926506ba1d171501d8a39f24de089c88be3fb3192afcd0ee6a9ed4afe099a`  `/tmp/bigsmall-g3-registered-plan.b5IDhp/live/workbench-evidence/paid-once/transport.json`
- `e3852389ef0d6b98d462d1710f3ba972791382a9d0b9f182001b7602e964a935`  `/tmp/bigsmall-g3-registered-plan.b5IDhp/live/workbench-evidence/paid-once/queued.json`
- `192e12142a4d78b14956731e645e44950d764a6d09062bd7fe79aa819a7916b2`  `/tmp/bigsmall-g3-registered-plan.b5IDhp/live/workbench-evidence/paid-once/simulation/phase11_1/runtime/sim-d26eb7ece808/rgbd-attempts/lease-9daebfdaede247cf/raw_episode_v3/raw-records.json`
- `e719cedebbb540cd6de3076d39906d6c6e9afb1baa34046498157410e16524fc`  `/tmp/bigsmall-g3-registered-plan.b5IDhp/live/workbench-evidence/paid-once/simulation/phase11_1/runtime/sim-d26eb7ece808/rgbd-attempts/lease-9daebfdaede247cf/raw_episode_v3/raw-artifacts.json`
- `b83bb18e3b41ce7921e56db2db810f6b576e199ad6780b0b9913d2d7f448bb0f`  `/tmp/bigsmall-g3-registered-plan.b5IDhp/live/workbench-evidence/paid-once/simulation/phase11_1/runtime/sim-d26eb7ece808/rgbd-attempts/lease-9daebfdaede247cf/raw_episode_v3/raw-envelope.json`
- `45a8907dbba80bb3b80dcbf68a36cedac30a1dba0d0d82200b7850e4a30cb977`  `/tmp/bigsmall-g3-registered-plan.b5IDhp/live/workbench-evidence/paid-once/simulation/phase11_1/runtime/sim-d26eb7ece808/rgbd-attempts/lease-9daebfdaede247cf/raw_episode_v3/allocation-ledger.json`
- `be215bd968896282a8f5b431ad21545220f9dde31483c2bac1961290a088c092`  `/tmp/bigsmall-g3-registered-plan.b5IDhp/live/workbench-evidence/paid-once/simulation/phase11_1/runtime/sim-d26eb7ece808/rgbd-attempts/lease-9daebfdaede247cf/raw_episode_v3/worker-source.json`
- `a0e92f084b1be87522861eca3acd114aabea6b50f7f7a70f8ca504766b23d9b8`  `/tmp/bigsmall-g3-registered-plan.b5IDhp/live/workbench-evidence/paid-once/simulation/phase11_1/runtime/sim-d26eb7ece808/rgbd-attempts/lease-9daebfdaede247cf/raw_episode_v3/raw-consistency.json`
- `42e0ae8300b439b8e26199434f8e1d2605bb6565ca2e24a7bb5be802e84b8d6f`  `/tmp/bigsmall-g3-registered-plan.b5IDhp/live/workbench-evidence/paid-once/simulation/phase11_1/runtime/sim-d26eb7ece808/rgbd-attempts/lease-9daebfdaede247cf/raw_episode_v3/frames/acquisition-1/depth.f32`
- `92b225e17fa1a966a3ea0243ead8ac1d16284a2bd08f92345a104af8fa21b5db`  `/tmp/bigsmall-g3-registered-plan.b5IDhp/live/workbench-evidence/paid-once/simulation/phase11_1/runtime/sim-d26eb7ece808/rgbd-attempts/lease-9daebfdaede247cf/raw_episode_v3/frames/acquisition-1/mask.u8`
- `1959ee145d76c318d022494b29d91fcbe3fe21cc91358446b93309a8db6d0633`  `/tmp/bigsmall-g3-registered-plan.b5IDhp/live/workbench-evidence/paid-once/simulation/phase11_1/runtime/sim-d26eb7ece808/rgbd-attempts/lease-9daebfdaede247cf/raw_episode_v3/frames/acquisition-1/source-frame.json`
- `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`  `/tmp/bigsmall-g3-registered-plan.b5IDhp/live/workbench-evidence/paid-once/simulation/phase11_1/runtime/sim-d26eb7ece808/rgbd-attempts/lease-9daebfdaede247cf/raw_episode_v3/frames/acquisition-1/instances.i32`
- `5f7052a5688ad3964600c5626bf5a1b3ae863ec18e417e38183fa3d7d952619e`  `/tmp/bigsmall-g3-registered-plan.b5IDhp/live/workbench-evidence/paid-once/simulation/phase11_1/runtime/sim-d26eb7ece808/rgbd-attempts/lease-9daebfdaede247cf/raw_episode_v3/frames/acquisition-1/rgb.png`
- `8d0e28a38a9150981d7e494d97b34daa790fa8bdc1a1ed5f8972fcf58b5cf02a`  `/tmp/bigsmall-g3-registered-plan.b5IDhp/live/workbench-evidence/paid-once/simulation/phase11_1/runtime/sim-d26eb7ece808/rgbd-attempts/lease-9daebfdaede247cf/raw_episode_v3/frames/acquisition-3/depth.f32`
- `92b225e17fa1a966a3ea0243ead8ac1d16284a2bd08f92345a104af8fa21b5db`  `/tmp/bigsmall-g3-registered-plan.b5IDhp/live/workbench-evidence/paid-once/simulation/phase11_1/runtime/sim-d26eb7ece808/rgbd-attempts/lease-9daebfdaede247cf/raw_episode_v3/frames/acquisition-3/mask.u8`
- `3e1b3f054314adf9d59c18a0249f1bae56cdcd2d95170e75184395e1cc431913`  `/tmp/bigsmall-g3-registered-plan.b5IDhp/live/workbench-evidence/paid-once/simulation/phase11_1/runtime/sim-d26eb7ece808/rgbd-attempts/lease-9daebfdaede247cf/raw_episode_v3/frames/acquisition-3/source-frame.json`
- `296e7f631d2393bee7963251538c52e852289838f295f5d7b4db5b1aa1004bf1`  `/tmp/bigsmall-g3-registered-plan.b5IDhp/live/workbench-evidence/paid-once/simulation/phase11_1/runtime/sim-d26eb7ece808/rgbd-attempts/lease-9daebfdaede247cf/raw_episode_v3/frames/acquisition-3/instances.i32`
- `20c49e8096679fef8bb8683a3274adfdfc52303851423bb3e52b9d8561ac0cb7`  `/tmp/bigsmall-g3-registered-plan.b5IDhp/live/workbench-evidence/paid-once/simulation/phase11_1/runtime/sim-d26eb7ece808/rgbd-attempts/lease-9daebfdaede247cf/raw_episode_v3/frames/acquisition-3/rgb.png`
- `cb89a03a12654a5864923383edd651033e0c1e66c6718eaef9cc6bdb09757803`  `/tmp/bigsmall-g3-registered-plan.b5IDhp/live/workbench-evidence/paid-once/simulation/phase11_1/runtime/sim-d26eb7ece808/rgbd-attempts/lease-9daebfdaede247cf/raw_episode_v3/frames/acquisition-2/depth.f32`
- `92b225e17fa1a966a3ea0243ead8ac1d16284a2bd08f92345a104af8fa21b5db`  `/tmp/bigsmall-g3-registered-plan.b5IDhp/live/workbench-evidence/paid-once/simulation/phase11_1/runtime/sim-d26eb7ece808/rgbd-attempts/lease-9daebfdaede247cf/raw_episode_v3/frames/acquisition-2/mask.u8`
- `d85d0cdbe7f6ea3e3c6f45a10fe8830cc401284debbe67b54bd7330fa7fdea79`  `/tmp/bigsmall-g3-registered-plan.b5IDhp/live/workbench-evidence/paid-once/simulation/phase11_1/runtime/sim-d26eb7ece808/rgbd-attempts/lease-9daebfdaede247cf/raw_episode_v3/frames/acquisition-2/source-frame.json`
- `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`  `/tmp/bigsmall-g3-registered-plan.b5IDhp/live/workbench-evidence/paid-once/simulation/phase11_1/runtime/sim-d26eb7ece808/rgbd-attempts/lease-9daebfdaede247cf/raw_episode_v3/frames/acquisition-2/instances.i32`
- `20c49e8096679fef8bb8683a3274adfdfc52303851423bb3e52b9d8561ac0cb7`  `/tmp/bigsmall-g3-registered-plan.b5IDhp/live/workbench-evidence/paid-once/simulation/phase11_1/runtime/sim-d26eb7ece808/rgbd-attempts/lease-9daebfdaede247cf/raw_episode_v3/frames/acquisition-2/rgb.png`
- `42c7f556ebc5d2c16bf3321d57a93fccfa25fe4d5c20d0eac41c194ee4da8f33`  `/tmp/bigsmall-g3-registered-plan.b5IDhp/live/workbench-evidence/paid-once/simulation/phase11_1/runtime/sim-d26eb7ece808/evidence_consistency.json`
- `6aaeb0b482cab54d97468f28be281cb8f13788199d3140d9e0d0ddc0c8802096`  `git:d7f5bded7afd5c6fa94d9b7c80f0381d8a611d12:src/cloud_edge_robot_arm/research/raw_episode_v3.py`
- `4eabd3bf9cdf15b3942c4a740781a95c22ea684f410853c853d0336952d7a303`  `git:d7f5bded7afd5c6fa94d9b7c80f0381d8a611d12:src/cloud_edge_robot_arm/vision/raw_recorder_v3.py`
- `4d263e2253abc520b922e2daa39d0044819dc87d638eee08a52288fa89f8fa65`  `git:d7f5bded7afd5c6fa94d9b7c80f0381d8a611d12:src/cloud_edge_robot_arm/vision/execution.py`
- `498efa2b2947d70cce8e311aa57a77fbcb50a978db592f44cba8d0ac2f5aa7e0`  `git:d7f5bded7afd5c6fa94d9b7c80f0381d8a611d12:src/cloud_edge_robot_arm/simulation/mujoco/backend.py`
