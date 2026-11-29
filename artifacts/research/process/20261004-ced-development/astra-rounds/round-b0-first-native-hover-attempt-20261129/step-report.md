# B0 首次在线 MOVE_ABOVE 的原生部分执行

在五条持久路由、两次派发复核后，原生记录器按原绑定将首个 MOVE_ABOVE 提交给技能执行器。第 158 步的完整积分状态 SHA、当前帧、原动作参数与冻结分支相符，入口处绑定仍有效。关节控制器在第 158、163、168 步各接受一条目标命令。第 169 步停止，共 11 个动作积分步。逐步读回的工件位姿和仿真时钟 11/11 与冻结参考一致。

首拒来自原子动作期间的周期监督。post-step 回调在 capture_supervision_frame 中完成采图后，reserve_supervision_plan 经 worker_call 抛出 WORKER_RUNTIME_SOURCE_INVALID，底层为 “supervision source is stale or historical; no effect replay”。未放宽时限或重放该操作。该消息本身不足以确定失效的具体字段。控制器未返回，未取得悬停末端误差。同一起点的离线分支有 780 步和 4.035125 mm 终端残差，两者仅作对照。

原始记录器标记 PARTIAL，完整性为 INCOMPLETE，原因为 partial_original_interval 与 partial_action_attempt。169/169 个全程积分记录、3/3 条命令、21/21 次采集均已登记。两个独立进程核对 SQLite 路由、部分动作、命令归属、工件位姿和源摘要，输出一致。此次仅一次开发悬停尝试，零重试、远程、正式及硬件；没有抓放或整机成功。
