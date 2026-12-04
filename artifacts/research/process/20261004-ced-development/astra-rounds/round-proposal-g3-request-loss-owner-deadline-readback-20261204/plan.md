# G3 已消费请求损失槽的归属超时读回

GPT-6.2 Astra，2026-12-04。原始运行位于 `/tmp/bigsmall-g3-plan-loss.m1jw40`。配套 plan.json 逐件固定 705 个输入原件及前轮计划、入口的 SHA256。

## 目标与原始偏差

读回 seed 984580 唯一已消费开发槽。两次 53/53 预检通过；外层 FAILED / PILOT_RUNTIME_TimeoutError，121.23338854685426 s。预期的正常导出未完成。证据封存和只读核验是本轮唯一执行范围。

## 时序与可证根因

按原运行源码 pilot_worker.py 709–728 核 run_visual_episode 返回后的 owner.check_active 位于两个导出之前。按 jobs/events 与 episode、worker-source 交叉定位 120 s deadline、归属失效与 TIMED_OUT 转移，保留每个原时间字段、时基、attempt/job/episode 主键。cost TIMEOUT 的 30.536 ms 与外层超时分别计时。bounded_model_call 在队列读取前后执行 check，其中 on_wait 同步补步，ExperimentClock 按 wall anchor 计算整步并只以已走步数推进 anchor。1296 步与等待积压解释相符；若缺队列、回调级时间戳，记录无法区分发布/取走结果的具体延迟，不宣称确定调度因果。

## 只读启动

先核完整逐件 SHA、路径集合与符号链接；新建独立私有读回根，原树只读，禁网、无凭据、禁运行 worker/模拟/模型。核原代码、claim、双预检与 launch 绑定，role-probe 独立记为前置。quiescent 状态复制 SQLite 和全部现存 WAL/SHM/journal，复制前后核哈希；只在副本上 sqlite mode=ro，PRAGMA query_only、integrity_check、sqlite_master、table_info 后使用真实列查询。若活动写入或副本缺页，停在证据不足。记录精确查询、键、行数、结果摘要，凭据及完整 raw 不外发。

## 请求和归属

分别核一份 30325 字节本地 PLAN request、wire-index、costs、预定 request loss、network.strace 的进程覆盖与实际 socket 地址族、run.exit/stdout/stderr。应用调用数、成本结算和网络传输独立计数；缺 wire response，旧 role 的成功响应不进入新槽。核实际 DB 行的归属、deadline、终态、事件顺序，按 episode 原因 WORKER_RUNTIME_SOURCE_INVALID、worker TIMED_OUT、外层 timeout 分层读回。

## 连续性与保护动作

解析原 allocation-ledger 所有 begin/end，按同一物理 episode/operation 序号及嵌套关系复核，每个 PHYSICS 完成递增一步、无缺口/重号/跨 episode；核前 120 settle、1296 wait、终点 1416。逐样本比对 physical-evidence 的 120..1416 共 1297 个连续 step 和 finite 数值，与 physical-outcome 及时间端点对照。settle 不外推为逐帧真值。逐件验证 raw-artifacts 内声明的文件摘要，覆盖缺项单列。末次 PHYSICS 2838 结束后，2839/2840 两个 COMMAND 与 2841 嵌套 CONTROL 在 1416 原地完成。以 execution 的 SAFE_STOP、skill_robot.safe_stop→stop→emergency_stop、backend.emergency_stop→hold_current_joints→_emergency_stop_observed→_apply_stop_control 静态路径解释保护性保持与急停控制；查 SAFE_STOP 前后 estop/stopped false→true、0步、成功。分别列原始操作类别与由调用链推断的成员名。ledger 未存命令 payload/角度和命令明细，禁止重建伪原件。

## 负控与验收

在只读副本对照一次错 job/role 或非连续 step，要求校验拒绝。确认零已派发技能、无采用计划，显式列出两次保护 COMMAND；空动作表不能解释为零底层命令。列出缺 commands.json/fault-events.json、缺完整 raw records/envelope，UNBOUND/INCOMPLETE 保持。输出可复查的源清单、分层时序、物理连续性表、停止证据与未知字段，在独立根重算摘要；任何不一致保留原始失败并交下一轮。无正式 G3 样本、无校准目录条目、无重跑或新槽授权。
