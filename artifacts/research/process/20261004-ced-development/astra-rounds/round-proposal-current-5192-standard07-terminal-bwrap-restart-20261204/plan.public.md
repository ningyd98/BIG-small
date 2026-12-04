# Standard‑07 外层 bwrap 的 poll 恢复判定

## 现场与证据边界

角色 RED 的 14 条原始记录中，同一 outer PID [PID]、start_tick [启动 tick] 先出现 syscall 7，随后三次 219，第一参数均为 [固定地址]。独立 idle receipt 的 outer 是另一个 PID，仅证明该拓扑可观测到 7。固定本机 x86_64 系统调用头和实际 bwrap 文件；219 是通用 restart_syscall，其编号或寄存器值单独均不能证明恢复哪项调用。原快照不含首次 freeze 前的完整固定回执。

## 限定改动

仅在新的无业务私有 host verifier 添加 READY 后、任何 freeze 前的先验取证及两次角色比较；原 gate、原正控/双 PIPE、产品、scope、原回执保持冻结。固定 owner pidfd、start_tick、pgrp、父子链、运行 exe 的实际 dev/inode/SHA、mount namespace/root、cgroup inode/InvocationID、caps=0、单线程和 NSpid。读取前后复核身份及同 unit；必须确见 outer poll(7) 并记录参数、时钟、barrier 与可核的 poll 目标。首次快照落在其他调用或未证身份则不准入。

## 转换证明

同一锁、bwrap 及 gate 等待布局做独立无业务正控，在 prefreeze 已固定的同一进程采集 poll→freeze/thaw→restart，记录 pidfd 连续性、challenges、时间、寄存器与可信 bwrap 等待路径。必要时用获准的独立只读系统调用轨迹证明 poll 中断至 restart 之间没有替代的 restartable 调用；未获准或无法建立连续性，不将 219 视为 poll 的旁证已足。不能以不同 PID 对照拼接。新验证器只允许该固定 outer 处于有证的 poll 或其恢复态；消除两次 roles 完全相等对易变 syscall 元组的依赖时，只规范化经证实的该字段为 poll-wait，保存两次完整 raw 并保持其他身份字段和授权时序逐项相等。

## 正反控制与终止

分别重放原 7 和同一已固定角色由 7 变为 219 的受控正例。测试缺前置 7、其他 PID 曾为 7、错误 tick/可执行文件/namespace/进程组、另一种可恢复调用转 219、顺序倒置、额外任务或存活后代、伪 marker/错 challenge、被替换 reaper 与提前退出，均须失败。reaper 仍须 PID1 实测 wait4(61)，gate 须 PID2 read(0,fd0)、seccomp2 和原终态限制。两次冻结、解冻间的挑战和成员闭包、完整 pidfd 以及防 fork/迁移要求照旧。两次独立正控、双流 EOF/真实 wait、100 ms/750 ms 和原资源证据经双冷读签收。角色连续性或闭包不充分时，回收仅可走原锚定同组真实 frozen=0 且 populated=0 路径；角色资格仍记不足。仅作无业务握手验证，不启动 06，不回填 05。

## 输入 SHA‑256

- `fbd6e4fd62c69568cf94ca6c9f256a7704757571f6948892b9859b1f578dcdff`  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-terminal-handshake-roles-failure-01.json`
- `9e8464bff84a0fcfb6a8f42ee08b39fbc0c37b86a76358e29d42782b7742007b`  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-terminal-idle-scope-roles-01.json`
- `eb40aa35259a1bca2b27a3acd06789527640af2d3eaa37b3acaa9354f3cb44a4`  `/tmp/bigsmall-standard10-bounded-driver-01/check_standard07_terminal_handshake.py`
- `1952d863377fb1d32144639accac52d7224730ac63e1d6b4487662f889c1dc59`  `/tmp/bigsmall-standard10-bounded-driver-01/standard07_terminal_gate.py`
- `e318903862396f96de3df57264e0158682b952fd3fb53ac23d876413e7b30f71`  `/usr/bin/bwrap`
- `e34e39ab6237ba98b63d03e677f80c780c7416b9374b747f46c474d1920809fe`  `/usr/include/x86_64-linux-gnu/asm/unistd_64.h`
- `e886c8b7a730f9c0d1a6bfe4e30481b2696a119d1e624f43966f8540a9f5586f`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-current-5192-standard07-terminal-handshake-20261204/plan.json`
