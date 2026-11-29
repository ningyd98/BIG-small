# G4 RW2 独立时钟与恢复资格读回

Astra 模型 gpt-6.2-astra。基线 4e2a5e1ceb15dbd8055de4a1ae8f78b4bd600af5。

## 问题与失败证据

只读实核临时 CPU 封存件：owner 返回 status=PASS/wall_pass=true，但 cpu_scripted=true、actual_authority=false；2 个状态、1 个执行器快照，0 个动作、0 个完整教师帧、T5 outcome=null，没有 source 物理证明。journal 1–11 连续，以 FINISH 结束。故障 START 后的注入 END 与后续表示运动停止的 FINISHED 不可互换。旧 recovery-0001 已有物理证明但无本代时钟证据。当前缺少 round57 指定的独立 verify_recovery_wall_receipt。临时件仅为原始诊断；不把 /tmp 的生命周期、绝对路径或模拟协议 hash 当真实运行前提。可由已固定的原 CPU 用例在独立临时目录重建等价反例。

## 阶段一：可信边界与严格解析

新增 verify_recovery_wall_receipt(output: Path, plan: dict) -> dict 只读入口，可用同包专用模块实现并在计划要求的生产器模块暴露。输入以经现有冻结协议 preflight 导出的可信预期 assignment、attempt、protocol hash、原 allocation_directory/input_directory 为准；从登记路径单独读取 canonical allocation 及其摘要，验证原 assignment、attempt、协议与绝对输出逐项相同。拒绝路径替换、symlink、越根、把另一临时账本/复制的目录自指为真。不得用回执自报路径定位权威、信任调用者注入的 outcomes/proof 或重取当前活时钟。对 CPU 夹具明确提供临时可信根，只产生 CPU 诊断。读取字节时同时计算 SHA，严格 JSON/JSONL，拒重键、非有限数、布尔冒充整数、缺尾/重复行/空原件；独立结果返回失败原因与可得前缀，不改原件、不重试或重新分配。

## 阶段二：独立时钟回执

重算 start 和 journal SHA；比较 start、terminal、OWNER_START、FINISH 所有公共身份、协议/分配、进程起始ticks/boot/namespace/offsets、lease nonce、平台证据冻结 SHA、clock api/id、CPU/actual/formal flags。确认唯一 OWNER_START、FAULT_BEGIN、紧邻因果的 FAULT_END、TERMINAL check 和最后 FINISH，record_seq 从1连续，无失败/未知kind/丢行，禁止伪造 summary 补证。BEGIN fsync 的静态证据只承担可回读范围；比较原 source_prefix、ordinal、追加的真实 START 字典与 raw-fault-events 原样字节内容、同 episode/step/S，核故障参数、后续 FINISHED 和原始物理步。对每个有记录的 D 原始 counter observation 逐项核 position/type/validated/上下界、单调、原 operation 窗一致、deadline=BEGIN_LOWER+60e9，终态 upper 严格小于两个 deadline。真实实现含未入 journal 的 tighten 读数，previous_accepted_ns 可落在相邻已记录数之间；不得伪造缺失读数或要求错误的逐条相等。可独立核对的 D 时窗、重算 age 与 S/step 分开报告；无法从现有记录证明的 operation_end 成本单列未知。

## 阶段三：动作、物理与开发资格

对完整开发资格交叉核 raw-step-journal 与 raw-observations/raw-actuators；逐步核 ACTUATOR_PRE(live k,S_k) 对原 k+1 行，PHYSICS_POST、相同快照合法重复、无漏覆盖。真实教师初次与逐动作采图、动作前后检查按其执行顺序同 episode/步/S 对齐 action-events、backend-commands、teacher-frames/unframed、故障运动终点与 recovery_start_step。逐动作比身份、原结果、步范围、半开命令范围、帧链/checksum 和采图；核最后动作/最后帧/成功的独立 T5 outcome 在 terminal 前，任何失败、残留 pending/unframed 或无动作均拒绝完整资格。核 raw 与 source 六件承载的相同 episode、原物理/命令/动作及故障内容，复用原 _recovery(source,row,fault,recipe) 完整重算并与 T5 和最后步/S对齐，不能只核源文件存在、计数非零或摘要自洽。汇出 receipt_integrity、wall_timing、physical_proof、development_eligible、具体缺证与 CPU/actual 来源。适当时 CPU 可标 FIXTURE_CLOCK_CONSISTENT；CPU 永不授予实际恢复资格。实际开发资格须可信实际来源+全时钟+独立物理proof同时满足。formal_wall_accepted=false、g4_measured=false，无任何离线读取自动带来实际权限。

## 分段验收与负控

每阶段先 RED 再 GREEN。阶段一检查跨 attempt/episode、伪造 allocation/hash、重定位、缺文件、多余/重复/越末记录、symlink。阶段二使用已封存 CPU 夹具及独立可手算的计数期望，篡改任一开始/终点、改变 D 域、截止等值/后移、短截 journal、删除中间 CHECK 再计算摘要、异常后伪造 FINISH、交换 START/FINISHED、作假 writer 成功均须拒绝对应范围。阶段三控制零动作反例、未配对 BEFORE/AFTER、换帧/末动作/命令区间、CPU 标签改成实际、伪造 T5 成功、只有成功物理源无 wall 三件、只有时钟合规无 source。正控可用临时完整的纯 CPU 同源夹具核对各层，一律只报 CPU；不可拼接旧0001和新时钟作为真实正控。旧 v1/v2 按原行为保持。针对真实例未验证的因果或签发来源标记不可证明；自洽哈希不证明抵抗能同时重写全部输入的对手。

## 范围、前置及停止

仅 reader、专用 CPU 测试及本轮证据报告。允许分段提交每段可用且显式 fail-closed 的读回层；阶段一/二即使成功也不得返回完整恢复资格。未来 v3 成为真实入口时才接入双重 PROVEN 判据。此次不迁移协议、不改旧 producer 或历史判据、不改原始字节。实施前核对 Git 输入及关联原来源，保存定向命令/退出码/RED/GREEN、复算摘要与首败，独审后报告。若只读材料无法绑定关键界面，保留为 INCOMPLETE，源格式变更另出计划。正式仿真、真实恢复、采图、积分、硬件、外部请求与新真实 allocation 均为零。

## Git 输入与临时原反例 SHA256

- `3195e51c9945ed7085f1727be60cebdf9e409be7a191c3450e702c78362418b2`  `src/cloud_edge_robot_arm/research/protocol_generation.py`
- `aba69e8815a9e4873b6cd5b1a8fffe1cdc8c3a5004b9f498559ea6a5cada9154`  `src/cloud_edge_robot_arm/research/protocol_evidence.py`
- `012e75c446622270da3db1f7c153716acd6027f8858f8d8609b2b07ddaf54a89`  `tests/test_protocol_generation_sources.py`
- `3244d7d14ccda8654f926abee83dc1ac9559db7aeca4ef7909a4ed131b36d3e9`  `src/cloud_edge_robot_arm/datasets/rgbd/teacher.py`
- `5dd08d0e57660c49044b321820d5ee83d52e6f1c026c494bbaae85eb31fe93db`  `artifacts/research/process/20261004-ced-development/astra-rounds/round57-recovery-wall/plan.md`
- `5b5f47a9f455e3731e58e14092252cadda4f97369aee2a167ccc3d354a9a8450`  `artifacts/research/process/20261004-ced-development/astra-rounds/round57-recovery-wall/plan.json`
- `85f23c5c705baecd931fd562bcf8eb07dea173d8f3a3d1f54d4dfb1d472c0c16`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-g4-recovery-wall-alarm-20261129/plan.md`
- `1b655d3512a4e7f8ee93e626cfa47fc163e837edf9e40876751be0a667db0371`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-g4-recovery-wall-alarm-20261129/green.log`
- `9b8084ce68ae2b6126b0a6a93375d583d516a690235ed0ed784e98a2c3d7c5dc`  `artifacts/research/process/20261004-ced-development/astra-repair-execution/R07/producer/raw/recovery-0001/attempt-1/raw-fault-events.json`
- `37517e5f3dc66819f61f5a7bb8ace1921282415f10551d2defa5c3eb0985b570`  `/tmp/pytest-of-ningyd/pytest-405/test_producer_wall_clock_cpu_p0/attempt/action-events.json`
- `37517e5f3dc66819f61f5a7bb8ace1921282415f10551d2defa5c3eb0985b570`  `/tmp/pytest-of-ningyd/pytest-405/test_producer_wall_clock_cpu_p0/attempt/backend-commands.json`
- `f4d75f766489d857998b61522abf742b53388fdd30ad4d7e62dacedf68590393`  `/tmp/pytest-of-ningyd/pytest-405/test_producer_wall_clock_cpu_p0/attempt/physical-terminal.json`
- `eaa9dc41c214a800d08fd5159bcd8d32c0d8ad957c06a2a74ecdd5db8f15917d`  `/tmp/pytest-of-ningyd/pytest-405/test_producer_wall_clock_cpu_p0/attempt/raw-actuators.jsonl`
- `a82800d5205223d98cd6aeeac53dbb42cc53a803d8f506d517f8df8eeb011bd6`  `/tmp/pytest-of-ningyd/pytest-405/test_producer_wall_clock_cpu_p0/attempt/raw-fault-events.json`
- `1750d2dbddf62cb32b44076df0a4ad4c2f1c0d50fa634033696547ec84963851`  `/tmp/pytest-of-ningyd/pytest-405/test_producer_wall_clock_cpu_p0/attempt/raw-observations.jsonl`
- `9365b560b46729dedbdb0bdb4a76ad1e8a433404b298c4c4284a42aaf9ee7799`  `/tmp/pytest-of-ningyd/pytest-405/test_producer_wall_clock_cpu_p0/attempt/raw-step-journal.jsonl`
- `8e86ae1d6293a2f7aebb8fabb07963111f49735767dacae77c9d429518bb65df`  `/tmp/pytest-of-ningyd/pytest-405/test_producer_wall_clock_cpu_p0/attempt/raw-wall-checks.jsonl`
- `37517e5f3dc66819f61f5a7bb8ace1921282415f10551d2defa5c3eb0985b570`  `/tmp/pytest-of-ningyd/pytest-405/test_producer_wall_clock_cpu_p0/attempt/teacher-frames.json`
- `98473f9cc47e4746cb69fb37148d86b0654d446d5c3604c2ac62be471b0af799`  `/tmp/pytest-of-ningyd/pytest-405/test_producer_wall_clock_cpu_p0/attempt/teacher-pending-observation.json`
- `37517e5f3dc66819f61f5a7bb8ace1921282415f10551d2defa5c3eb0985b570`  `/tmp/pytest-of-ningyd/pytest-405/test_producer_wall_clock_cpu_p0/attempt/teacher-unframed-actions.json`
- `db9f85352f3fa86d21ac275a6ce11f71e5c7464ff2710584399e22c719d133d3`  `/tmp/pytest-of-ningyd/pytest-405/test_producer_wall_clock_cpu_p0/attempt/wall-start.json`
- `7a92f93fa3c4c5c679f745980a82958976edb4bede1d86beb180326c1341deaa`  `/tmp/pytest-of-ningyd/pytest-405/test_producer_wall_clock_cpu_p0/attempt/wall-terminal.json`
- `7eaccc47579a145bc8cd62812d279ac5713787bac01e5920b1348308fe28a9e4`  `/tmp/pytest-of-ningyd/pytest-405/test_producer_wall_clock_cpu_p0/allocations/recovery-0002-attempt-1.json`
