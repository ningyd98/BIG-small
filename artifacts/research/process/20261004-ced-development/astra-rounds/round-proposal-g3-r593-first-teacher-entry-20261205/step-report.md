# r593 的 Workbench 零步采集与来源复核

提交 `03b5b4d8` 将用户选定的 ID7、75 mm 资产纳入普通 Workbench 的登记配方。该配方仅接受单个 MuJoCo RGB‑D 采集任务。它固定历史 r593 XML 原字节、实际编译用的顶视覆盖、物块初始姿态及相机标定。正常 reset 在原物块位姿写点应用 yaw 0.11 rad。未提交配方的任务继续使用原复位入口。

| 种子 | SQLite 终态 | 复核结果 |
| --- | --- | --- |
| 1824623731 | FAILED | 初始化后读取模型属性时异常。未 reset、未取得实例帧，原租约已释放。 |
| 1586068249 | SUCCEEDED | 实拍帧确认 ID7。回执取用了领取前的尝试号 0，独立核验拒收，SQL 中实际执行号为 1。 |
| 1871159307 | SUCCEEDED | 实际活跃尝试和回执均为 1，唯一租约释放，两个独立禁网进程的结果逐字节一致。 |

最后一行是本轮有效运行。实际采集使用软件 EGL 的 llvmpipe。顶视分辨率为 320×240，标定 ID 为 `11612b15350b3a41`。正常 reset 和同状态三遍 RGB、深度、实例渲染的所有操作都在第 0 步。计数为零物理积分、零命令、零故障、零 planner 工厂调用。实际源文件、SQLite 终态、模型、相机、相同 episode 和 RGB‑D 文件都已交叉复核。

OpenCV 在原始帧检测到唯一 ID7，实例图中有 404 个标记像素。独立光学复算记录中心误差 0.745 mm、法向差 0.223°、最大平面残差 0.638 mm。遮盖标记像素的派生图返回 `UNKNOWN`。此次只量测一个静止时点，动作时域、运动不确定界、最终放置和正式九组均未测。合格组新增零。

最终源码代的禁网回归共 174 项通过，覆盖 r593、既有 Workbench 在线 v4、R439 和运动残差。另一条包含旧 HTTP 工作台用例的探索性命令在输出 11 项结果后长时间无新输出，已中断，未纳入这 174 项。

复现入口为 `SimulationWorkbenchService.validate → create_run` 和正常 dispatcher 的 `poll_once`。输入为 `MUJOCO / RGBD / CAPTURE_ONLY / SINGLE / S01_NORMAL_STATIC / PCSC`、单一未用种子、默认网络和故障配置、无随机化。指定 `parameter_overrides={"r593_reset_recipe":"teacher.reset.recipe.r593.v1","timeout_seconds":120}`。每个新的实跑使用独立工作目录和租约，历史三份运行均保留。SQLite 和完整媒体留在本机私有归档。

[公开复核回执](verification.public.json) · [模型属性异常](../round-proposal-g3-r593-model-evidence-property-20261205/plan.md) · [尝试号来源修订](../round-proposal-g3-r593-owned-attempt-20261205/plan.md)
