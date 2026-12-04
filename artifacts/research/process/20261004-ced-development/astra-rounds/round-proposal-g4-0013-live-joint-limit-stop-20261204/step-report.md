# G4 0013 首次硬限位与隔离停止验证

原始 0013 在第 1,625 步首次越过右指 40.100 毫米含容差边界，实测 40.120728 毫米。原逐步日志的第 3,251 行是该物理观察，第 3,252 行是下一步执行器记录。原执行随后又积分 1,490 步、接受 299 条命令，无急停记录。共 225 个越限样本。既有评分仍为 APPROACH 超时，独立物理终态包含 HARD_JOINT_LIMIT。原件无逐步接触力证据。[既有评分读回](../round-proposal-g4-0013-dispatch-readback-20261202/step-report.md)

| 核验路径 | 观测结果 |
| --- | --- |
| 冻结运行树、定向故障夹具 | 真实第 10 步首次越限，仍推进至第 25 步的夹具上限 |
| 隔离候选、同起点定向故障夹具 | 保留第 10 步的物理快照及同一步执行器记录。实跑教师 MOVE_ABOVE 记为 INTERRUPTED，无后续物理积分、执行器记录、控制写入或接受命令 |
| 隔离候选、无越限对照 | 推进至第 25 步的预设上限，4 条教师动作命令正常被接受 |
| 原 0013 顺序回放 | 跑两次，每次保留原样前 3,251 条，停止于首次越限，第 3,252 条未送入 |
| 阈值及异常对照 | 45 项臂与双指边界数值检查、3 项日志或墙钟竞争检查通过。同会话重试步进、发令、保持、重置或再次派发等 9 项均被拒绝 |

故障夹具在教师首次发令前设置右指合法起始位置和向外速度，由真实 MuJoCo 积分产生越限。两种夹具各使用软件 EGL，在独立目录运行。候选将原评分的关节限位谓词与记录入口共用，隔离回合锁存首个错误并保留部分日志。故障回合没有最终放置，无独立放置结果。测试使用开发派发封装，正式墙钟所有者路径、实体执行和原池新槽均未运行。已核对 84 项源输入哈希，13 项原分配仍止于 0013。两次独立冷读输出逐字一致。[Astra 计划](plan.public.md) · [核验数据](verification.public.json)

## 本地复现

将冻结 G4 v5 runtime 复制到独立目录，用 `git apply --unidiff-zero candidate.patch` 构建候选。将 `PYTHONPATH` 指向该副本的 `src`，用项目 Python 解释器从副本目录运行下列入口。复现目录应使用空路径。原始数据目录为 `cache/research/proposal-all-tests-sol62-20261130/g4-canonical-prefix-0013-01/recovery-0013/raw/`。

- `regression_replay.py RAW_DIR OUTPUT` 从原始逐步日志读取两个序列并形成停止点证据。两次独立运行使用 `replay-a` 和 `replay-b` 两个输出目录。
- `regression_native.py RAW_DIR/execution-plan.json OUTPUT fault|safe` 通过真实后端、教师动作、动作派发记录和收尾落盘运行。冻结副本的故障模式预期在零尾部断言处失败。MuJoCo 使用 `MUJOCO_GL=egl EGL_PLATFORM=surfaceless LIBGL_ALWAYS_SOFTWARE=1`。
- `cold_verify.py RAW_DIR EVIDENCE_DIR` 检查原记录、两份顺序回放和三个实跑目录。原版故障目录命名为 `red-native-02`，候选目录命名为 `green-native-fault` 和 `green-native-safe`。将两次回放的标准输出分别保存为 `replay-a.json` 和 `replay-b.json`。

后续两个独立夹具已接入生产墙钟路径。首次越限步的物理与 BOOTTIME 日志一致，安全对照推进至第 25 步。两案均为开发资格结果。[生产墙钟实测](../round-proposal-g4-hard-limit-wall-owner-20261204/step-report.md)
