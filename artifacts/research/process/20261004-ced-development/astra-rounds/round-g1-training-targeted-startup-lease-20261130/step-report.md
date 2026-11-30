# 指定训练启动事务

基线 0571735b 的 SQLite 取租约按 backend 和优先级排队；普通 worker 随后开始 attempt。新管理入口 prepare_training_target 经过原工厂重新验证发行协议，返回两槽各自固定的 run、scene、seed、task、plan 和协议摘要。准备过程只读。上游获授权后才能提供已经登记在指定库内的 job，其 reproducibility_hash 必须是该槽协议 SHA256。

训练调用顺序为 prepare_training_target → target.lease_existing_job(worker, job_id) → 原 SQLite acquire_lease 事务。worker 指定 job、run、协议摘要；查询还检查 backend、排队、未取消、零 attempt 和无 operational lease。上下文先以原 heartbeat 确认，再向调用者交出真实 pre-attempt 租约。结束时按 job/worker/lease 核对并原子写入关闭事件、INTERRUPTED 状态和 released_at。上下文只供准备检查；正式运行的消费与移交仍需独立设计。普通 poll_once 的调用方式保留。

## 实际验收

以两份真实协议为父，测试运行名、场景名及摘要均加独立测试域。仅在系统临时目录创建真实 SQLite 数据库。较早入队的 B 优先级为 99。两个 worker 并发请求 A，恰有一人得到 A，B 仍在队列。交叉绑定拒绝，A 租约经 heartbeat 确认。异常后关闭，显式按 INTERRUPTED → RECOVERY_PENDING → QUEUED 重排，取得不同租约。旧租约不能关闭新租约；经过真实一秒 TTL，heartbeat 拒绝，原 expire_leases 返回该作业。普通选择取得 B，之后 B 的管理入口异常亦正确关闭。

原视觉租约读回在真实但仅 LEASED 的作业上返回 worker job identity/status/lease source invalid。签名仍需同一 RUNNING 作业、唯一活跃租约、同 worker 的唯一 open attempt 和同次现场视觉来源。这里没有签名或现场光学判断。

独立 Python 进程只读打开临时库，核到两项 INTERRUPTED、四项已关闭租约、零 attempt。verify-1 是较小的初次验收；verify-final 与 verify-2 结果一致。运行 verify.py 可重建完整验收，工作目录取开发树根，使用项目 Python 3.12 并设 PYTHONPATH=.:src。临时库退出后自动回收。

本轮仅验证管理宿主与 SQLite UTC 仓库；已发行运行树未更新。真实训练执行需明确授权、绑定真实库及 job、纳入核准部署代，并实现从准备阶段向活动 attempt 的有权限交接。本轮未使用真实槽、硬件或物理步骤。
