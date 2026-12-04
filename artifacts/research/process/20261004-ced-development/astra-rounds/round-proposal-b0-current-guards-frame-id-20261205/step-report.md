# B0 软件帧标识修正

首次 AB 进程在构造软件帧时将 `observation_id` 与 `frame_id` 分别赋成不同值，被发布版 `RGBDObservation.model_validate` 拒绝。该原件在进入 WAIT 前退出，原始 stdout、stderr 与退出码保留。

修订只涉及私有计量夹具。每个合法 attempt 仍产生独立的新帧标识，并将它用于两个必须相同的字段。原生产校验器、归档图像和深度字节、真实角色、SQLite 和租约路径按原方案使用。后继独立 AB/BA 两组通过普通采集、PLAN 预留和八次回调，产生四组机器收据。该帧仅用于软件分项，零物理积分、零云端费用。

[原失败指纹及修订计划](plan.md) · [后继计量证据](../round-proposal-b0-current-guards-accounting-20261205/step-report.md)
