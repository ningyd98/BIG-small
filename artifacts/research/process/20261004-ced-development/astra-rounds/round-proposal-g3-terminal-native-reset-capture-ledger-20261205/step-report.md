# Workbench 零步急停的独立证据

隔离的 MuJoCo 开发试次 0523 在第 120 步停稳。按原失败出口先后接受 hold 与 emergency stop。停机的三项后端操作为 hold 命令、急停命令与嵌套 control apply。前后全状态比较只改变了急停锁存位，期间零额外积分。前后取样分别为 0.135830 和 0.133780 毫秒，TERMINATION 记录区间 1.638331 毫秒。5 毫秒是离线观测合格线。上游拒绝由软件夹具提供，零模型请求、零技能，物块区外，稳定放置 0 秒。

唯一原生进程在已写出可核证据后因首版读者拒绝嵌套 RESET 采帧而退出 1。第 0 步的 RESET 包住一次 CAPTURE。acquisition-1 引用 operation-2，采帧在 SETTLE 前结束。新读者核对这段真实边界、原帧媒体和贯穿 247 项分配的原始账本。最初的拒绝、原始调用及全部 35 件原件均保留。两独立进程在只读挂载从同一原件重算，回执一致。旧 v3 判定仍为 INVALID，理由是 terminal_snapshot_mismatch。新附属证据为 COMPLETE。原有的真实 Sol 0522 没有登记过附属证据，读出 MISSING。

该证据限软件仿真的原生停机与只读回放。真实 Sol 新帧的正式校准准入、动作许可、原 v3 图一致性与正式 G3 放置仍需各自取得原始证据。

[独立验证回执](verification.public.json) · [原生诊断入口](native_stop_transition.py) · [只读验真入口](read_transition.py) · [RESET 负控入口](check_reset_negative.py)

最终定向回归 88 通过。正常视觉入口对已绑定、尚未绑定及槽分配报错三种诊断请求均提前拒绝。真实 RESET 原件的 22 组变体全部被拒绝。最新读者与首次原生产出的源码摘要分别记录。[普通入口与账本 ID 补验](../round-proposal-g3-terminal-reject-live-entry-20261205/step-report.md)
