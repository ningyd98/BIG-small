# G4 RW2 原操作限时器收紧

规划模型 gpt-6.2-astra。基线 d8bb07e69592ed38f5b49bc0b9fe9056ef619180。

## 问题及原始证据

round57 Task 2 第64–65行要求一次 outer 1800s alarm 内收紧。现有 wall_deadline 只在进入时 setitimer 并 yield None；_run_physical 的 owner.begin_fault 返回后直接注入。BEGIN_LOWER + 60_000_000_000 的独立 D 检查已存在，但故障阶段没有单次 alarm 的相应提前唤醒。上一片 CPU 147 通过、31 未选；此缺口由源码确认，本轮尚无实际失败或 RED 运行。

## 授权与范围

只改本计划 JSON 指定的生产器和 CPU 测试，另存本轮证据。实施前复核所有哈希及首次注入位置。v1/v2 的 execute_recovery_once 和旧 wall_deadline(seconds) 调用保持既有时限、语义、异常及输出；不在其 CLI 打开开发路径。开发模式使用明确的包内入口、既有真正 held renderer lease、已有 plan 和私有 wall context；在 _run_physical 的正常开发调用中实际使用收紧句柄。开发路径缺有效句柄须在场景/积分/注入前拒绝或由该入口创建唯一 outer；严禁保留可绕过收紧的生产租约路径。不要通过 JSON 字段、命令行、调用者对象或裸数字赋予授权。

## 计时契约

在单一 operation 上下文入口用冻结 Linux CLOCK_BOOTTIME 整数 ns 固定 op_start 与 op_deadline=op_start+1800e9；生产只经既有 _recovery_wall_boottime_reader 获取原域读数，确保与该 held lease 的 owner 在同进程/boot/time namespace，CPU 私有工厂可供同域脚本时钟。不得从当前时刻重新开始 outer，也不用 monotonic、UTC、S、getitimer 剩余量或另一时钟推 D。fault_deadline 只来自同一活 owner 实际持久 BEGIN 的 lower_ns+60e9；使用原记录且校验一致性，禁止由 caller 传 deadline/now 或从可改文件重建权威。owner._counter 的检查与原 BEGIN/END 取样原样保留。延后或重复调用每次取该 owner 经过验证的当前 D，目标截止永远取已固定截止与 fault_deadline 的较早者。若 now>=截止立即拒绝，不以 setitimer(0) 表达过期。arm 仅为最佳努力；避免转换舍入或晚调用人为延后已有更早的 alarm。可在 rearm 前检查原已占有 alarm 的更短剩余量作为额外上限，绝不用其生成或延展 D 证据。若同一目标已 armed 应无需重置；仍须重新核对 D。首次从 operation 切到更早 fault 截止才应改实际 timer。

## 首个故障门及生命周期

先从私有 outer 持有 active handle，再进入既有 _run_physical。绑定 owner 与 exact lease 一次；持久 BEGIN 成功后、唯一真实 inject_fault 调用之前收紧。若 BEGIN/绑定/D检查/设表失败，保留首败和已有 BEGIN，注入次数为0，END缺失如实封存；后续 END/动作/TERMINAL 仍独立核 D。不得嵌套 alarm、覆盖正在占用的 timer 或另启线程。仅主线程、唯一进程、原上下文、同一 lease/owner 可收紧；旧句柄、跨线程/进程、跨 owner/lease、伪造或调用顺序错误均须在改信号前拒绝。到期 handler 设一次性失效状态并抛原预算异常；捕获异常不能复活句柄。退出前使句柄失效，禁用自有 timer、恢复原 handler；覆盖初装和 rearm 部分失败、异常清理并保全首因。确保恢复失败可见。不要增加独立 watchdog 或实时保证。

## RED与CPU验证

先冻结未改源码的预期 RED。新增 test_recovery_wall_alarm_tightens_without_reset 类定向用例，使用受控信号操作记录与独立只读计算重新核对：fault 早于 outer、fault 接近 outer 结束、延后首次调用、重复收紧、等值/超时、D 回退/读失败、handler 过期、非主线程、已有 timer、嵌套/过期/跨 owner/伪造 handle、局部安装和 rearm 失败后恢复。嵌入真实开发 _run_physical、原 owner 与上一片 CPU 原注入方法，证明 BEGIN→收紧→注入→END；故障门拒绝时实际注入计数0，已分配原件与首败可独立读回。原旧 API 用例、旧物理路径 CPU 用例仍通过，无新 v1/v2 wall 输出或 BOOTTIME 依赖。信号测试在独立进程跑，保护主测试进程 timer；无需等待真实超时。将 RED、GREEN、精确命令、退出码、软件源与结果 SHA 汇入报告，独审最早截止与异常清理；见新根因/计划外失败保全并另报 Astra。

## 运行与验收

只准 CPU 软件验证和临时输出。ITIMER_REAL 只请求 Python 尽早唤醒，C 调用可延迟且宿主挂起语义不由它证明。准入仍取真实 D 上界和现有回执检查。通过只证明开发计时器软件路径；不产生 G4 实测、RW3、v3 放行或正式计时验收。后续真实试次仍需 round57 全部原有前置及单独放行。操作系统信号/计时能力、无活动 alarm、有效租约、平台证据和真实 owner 身份须逐项满足。实际仿真、真实故障注入、积分、曝光、硬件、正式及外部调用均为0。

## 输入 SHA256

- `909031a2a81cde21d793cc05143643b350b05ca5af1d685c35d07b1d7bbbe98c`  `src/cloud_edge_robot_arm/research/protocol_generation.py`
- `0ec4ab689809feb586ce11b689f81272b45bc25481262566eeb7a49f8ac28afe`  `tests/test_protocol_generation_sources.py`
- `5dd08d0e57660c49044b321820d5ee83d52e6f1c026c494bbaae85eb31fe93db`  `artifacts/research/process/20261004-ced-development/astra-rounds/round57-recovery-wall/plan.md`
- `5b5f47a9f455e3731e58e14092252cadda4f97369aee2a167ccc3d354a9a8450`  `artifacts/research/process/20261004-ced-development/astra-rounds/round57-recovery-wall/plan.json`
- `b0fac507def6ac6268f780403fe398bd1bce3067e425b4ba4a942221d7d60e37`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-g4-producer-wall-checkpoints-20261129/plan.md`
- `d9a6b29281bc7a9695971c8a6aabeb44e78bb849fcd970217616649f85c7cab9`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-g4-producer-wall-checkpoints-20261129/spool-final.log`
- `1f7dd09001b4b288a81ccdf44adb2682ffeecd8276c82ea59dc525c5888cf7f6`  `artifacts/research/process/20261004-ced-development/astra-repair-execution/R07/producer/recovery-wall/implementation/task1/platform-evidence/report.json`
