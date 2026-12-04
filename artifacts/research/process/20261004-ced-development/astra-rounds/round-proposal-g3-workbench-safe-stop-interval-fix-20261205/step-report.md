# Workbench 视觉失败出口的实际停机命令取证

冻结的真实 Sol 试次 2026120507 在物理步 120 发出 `hold_current_joints` 和 `emergency_stop`。两命令的父区间引用悬空。重新核对 20 件原始文件后，两个独立读取仍得到 `referenced_interval_missing` 和 `terminal_snapshot_mismatch`。原始图保留为 `INVALID`。

在视觉失败出口，用现有 `TERMINATION` 区间记录原有停机调用。七个回归用例覆盖正常停机、有无记录器、在线成功、审计进入或退出失败、停机异常和叠加异常。修改前五个用例失败、两个对照通过。修改后包含原始图、视觉执行和重新采集对照在内的 136 项通过。停机异常仍传出原异常，审计故障下仍只调用一次停机。

独立诊断以 S01、种子 2026120508 运行真实 MuJoCo 和软件 EGL。用夹具在上游提供拒绝结果，由正式视觉执行入口调用真实停机。120 个原始物理样本、三次采集、两条真实命令和零技能均入账。两条命令的同一父区间完整包住实际命令时标，停机未增加物理步。两个独立进程核验 19 件原件后给出逐字一致结果。伪造父 ID 与调换命令顺序均被拒绝。最后一次积分样本与急停后终态的唯一差异仍为 `estop_engaged`。因此 v3 只剩 `terminal_snapshot_mismatch`，图仍为 `INVALID`。原件末态物块中心距目标区中心 0.353553 米，位于目标区外，放稳时长为零。

真实模拟证据的源身份为 `SOFTWARE_ONLY`，上游拒绝由夹具注入。本轮零云请求、零实体运行、零正式样本。第一次设置夹具时在模拟器初次重置前缺少 episode 身份，零物理步终止并保留错误。终态锁存需要后续独立版本化取证。[核验回执](verification.public.json) · [终态设计](../round-proposal-g3-workbench-terminal-latch-evidence-design-20261205/plan.md)

从候选代码工作目录运行。原工作区用于定位既有渲染锁和 EGL 探针，输出路径须为一个新的私有目录。

```sh
PYTHONPATH="$PWD/src:$PWD" BIGSMALL_VLM_ALLOW_PAID_CALL=false \
  python -B "$round_dir/native_stop.py" "$workspace" "$output"
PYTHONPATH="$PWD/src:$PWD" python -B "$round_dir/read_stop.py" "$output"
```
