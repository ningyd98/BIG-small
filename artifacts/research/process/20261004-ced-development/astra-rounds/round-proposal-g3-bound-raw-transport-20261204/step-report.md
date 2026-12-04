# G3 独立模拟槽的 PLAN 丢包与停机

开发槽 `dev-g3-plan-request-loss-984580::B0@5` 走原 pilot executor。两次启动前复核确认历史运行树的 53 项 worker 来源全部匹配。种子 984580 与 4,848 条既有参考中的最近几何间距为 2.617 毫米，高于登记的 2 毫米要求。默认 Franka 场景完成一次真实复位和 120 步落稳。本机源树有四项不同，当前角色核验入口拒绝历史角色报告。

真实 RGB-D 首帧重建出逐字一致的 30,325 字节 GPT‑6.2 Sol 请求。原网络调度在上行模拟丢包，本地成本记录用时 30.536 毫秒并结算为 `TIMEOUT`。独立网络命名空间和系统调用记录确认零远端请求、零回包。SQLite 最后一个启动阶段为 `RESERVE_PLAN`，没有完成、采用计划或发布动作回执。

本地请求结算后，作业继续等待，总墙钟 121.233 秒，最终 `TIMED_OUT`。第 1,416 步保护停机生效，急停状态从关转开，停后零积分。零技能动作。物块最终在目标区外，放稳时长 0 秒。两个独立只读进程逐件核对 705 份原件，回执逐字一致。生产记录器保留 `UNBOUND/INCOMPLETE`，本槽的正式 G3 增量为零。

本机原件位于 `cache/research/proposal-all-tests-sol62-20261130/g3-plan-request-loss-984580`。原运行、调用入口、两个冷读回执及现行角色拒绝均已核对。[核验结果](verification.public.json) · [归属超时与证据缺口](../round-proposal-g3-request-loss-owner-deadline-readback-20261204/step-report.md)
