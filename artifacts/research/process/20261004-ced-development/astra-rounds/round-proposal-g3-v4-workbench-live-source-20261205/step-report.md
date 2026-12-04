# 真实 Workbench 的 Sol 回包、重拍与在线 v4

提交 b9120f39 把在线录制器接入正常 Workbench worker。登记绑定唯一真实作业、首个尝试、租约、源代和角色。从正常入口完成一次实际复位。第二次读取租约失败或身份变化时，原停机照常，在线 v4 保持未绑定且不发布清单。在线来源冷读从两份独立封存的终态 SQLite 副本、原来的 worker-source、原图与相机见证重建。

软件回归 **246 通过**。八项无费预算对照通过。无网队列走到真实录制器安装和唯一首帧，预留一次本地请求预算，实际 HTTP 零次。失败出口在第 120 步安全停机，v4 未封，生命周期在 RESET 后记录 ABANDON 并正常卸载、关停。新角色重认证实发四次 GPT‑6.2 Sol，3,108 token，零物理步与命令。角色双读一致。

新业务种子 1007387397 只发 **一次真实 GPT‑6.2 Sol 请求**，849 token。源帧至响应 4.714 秒。登记的受控持有多等 1.645 秒。Worker 与 SQLite 各自确认原帧龄上界约 6.529 和 6.866 秒，均在 10 秒内。原八步计划被采用。本地对过期帧仅扣一次重拍预算，独立连接实际在调用相机前读取到 TAKEN，随后保存 acquisition-4 为新的 SOURCE。新帧在第 120 步采得，因采集专用模式按原路线安全急停，零普通技能、零停机后步。最终物块在目标区外，稳定放置 0 秒。实际金额未从回执取得。

在线 v4 图经两个独立禁网进程复算为 **COMPLETE / SAFE_STOP_LATCH**。终态作业和尝试均已结束，唯一租约已释放。原 v3 仍为 INVALID，理由是 terminal_snapshot_mismatch。首次整包冷读的旧查询在只读 WAL 目录打不开 events.sqlite。以完整数据库家族的私有副本重读后，两份结果字节一致，75 个已封存原件前后一致。旧冷读失败和原回执保留，业务请求未重放。

本次公开验收覆盖真实模型回包、计划采用、重拍、在线原图和最终无放置结果。持续物理评分仍为 INCOMPLETE，正式 G3 放置成绩未新增。完整试次数据仅留本机私有归档。

[公开回执](verification.public.json) · [登记种子修订](../round-proposal-g3-v4-workbench-fresh-seeds-20261205/plan.md) · [租约复核修订](../round-proposal-g3-v4-workbench-bind-rollback-20261205/plan.md) · [冷读修订](../round-proposal-g3-v4-workbench-cold-sqlite-copy-20261205/plan.md)
