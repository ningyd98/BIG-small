# G4 v3 开发恢复 0002 实跑回执

正常 CLI 预检核实 assigned recovery-0002、attempt 1、eligible=true，基于冻结 v3 generation 及本轮完整项目 Python 输入登记。取得独占 EGL 后再预检并执行，原 producer 独占 renderer、共享原分配账本。一次分配，无补跑。运行时故障从第 120 步开始，于第 360 步结束，第 361 步进入恢复。实际保护闹钟在教师动作未返回时中断。首因 BudgetExceeded: recovery operation wall alarm expired，序列化附因 backend command has no unique actual teacher dispatch。CLI 退出码 3。两把锁均已释放。

保留 4,221 个原始状态、4,220 个执行器样本和 6 项完整动作事件，末个完整动作 MOVE_TO_REGION，结束步 3640。独立冷读校验全部13项原始载荷，共49,232,176字节；另有原 result.json。8,475 条墙钟日志的信封核验通过，时钟评价 NOT_VERIFIED，独立物理 source/attempt.json 缺失，development_eligible=false。该结果不能提供成功恢复所需的物理或60秒成绩。详细失败见 independent-readback.json。

共享200个分配中，v1 的 0001 为原开发 PROVEN，v2 未分配，v3 的 0002 为 FAILED，剩余198个。正式 G4 未测，零模型、硬件及重试。plan.json 绑定原协议与开发来源；preflight.json、actual-cli.json、independent-readback.json 分别为预检、实跑和独立冷读；原始批量文件在原登记目录留存。
