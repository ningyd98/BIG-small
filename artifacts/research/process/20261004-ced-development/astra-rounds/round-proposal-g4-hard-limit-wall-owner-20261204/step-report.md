# G4 硬限位停止的生产墙钟路径实测

隔离候选持有原共享 EGL 和生产者锁。两个本地开发夹具各运行一次，实际使用软件 EGL llvmpipe、真实 BOOTTIME、生产闹钟、墙钟所有者和原教师派发。越限例在首次指关节越界的第 10 步保留物理采样和同一回合的 PHYSICS_POST 墙钟记录，停止时右指为 40.828663 毫米。无越限对照经过该步后继续至第 25 步的诊断上限。[Astra 计划](plan.public.md)

| 实际记录 | 越限例 | 无越限对照 |
| --- | --- | --- |
| 最后物理步与最后执行器 PRE | 第 10 步 | 第 25 步 |
| 已接受的命令步 | 9 | 9、14、19、24 |
| 墙钟日志条数 | 31 | 61 |
| 故障开始至失败终态的 BOOTTIME 上界 | 120.973 毫秒 | 180.554 毫秒 |
| 教师派发终态 | INTERRUPTED，硬限位 | INTERRUPTED，诊断上限 |
| 全进程墙钟与峰值 RSS | 1.28 秒，300,432 KiB | 1.34 秒，298,816 KiB |

越限后没有新的已接受命令、控制写入、PRE 或物理积分。八项同会话重试均拒绝，关节目标和当前控制输出保持触发时状态。两个过程都在退出时恢复了原报警处理器和计时状态。两个独立冷读输出逐字一致，生产校验确认回执完整，并因日志包含实际失败记录拒绝恢复资格。两项生产绑定反证和四项日志顺序反证均拒绝。[独立复算与原件摘要](verification.public.json)

部分来源序列化未取得完整教师动作，因此返回二级 `IncompleteEvidence`。原始物理、执行器、教师待确认帧及墙钟记录已保存，首个硬限位异常仍是越限案的终止原因。两案均无最终放置。夹具故障和控制上限仅用于资格验证，真实报警超时、宿主挂起、正式在线和训练均未运行。已重新核对 130 项输入与原 13 槽，0014 仍未分配。

## 复现入口

在独立导出中应用上一轮候选补丁，按原相对路径放入冻结的 BOOTTIME 平台证据。使用项目虚拟环境，从导出目录载入隔离的 `src`。将 `prepare.py DEV_ROOT ORIGINAL_EXECUTION_PLAN` 生成的私有计划及分配固定后，依次运行 `run_fixture.py DEV_ROOT SHARED_EGL_LOCK ORIGINAL_RENDERER_LOCK fault` 和 `run_fixture.py DEV_ROOT SHARED_EGL_LOCK ORIGINAL_RENDERER_LOCK safe`。实际失败预期退出 3。将每案的退出码和 `time -v` 回执分别写入 `DEV_ROOT/audit/{fault,safe}.exit` 与 `DEV_ROOT/audit/{fault,safe}.resources`，再分别在两个空进程执行 `verify.py DEV_ROOT`。[计划准备](prepare.py) · [原生入口](run_fixture.py) · [冷读入口](verify.py)
