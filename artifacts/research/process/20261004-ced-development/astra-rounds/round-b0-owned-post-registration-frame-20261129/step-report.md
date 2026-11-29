# B0 登记后重采在第 160 步停止

原动作门在 CLOUD_RETURN 返回 UNKNOWN，持久路由签发了 REOBSERVE 和具名采集 claim。原 VERIFY_ADVANCE 将物理状态从 159 步推进到 160 步。后端随后返回 RuntimeError('observer callback cannot mutate or step the backend')。相机日志最后一次曝光仍在 159 步，只有最初一张具名在线观测。没有取得登记后新帧，故无新帧的时序、误差界、可见性或悬停候选结论。

源码显示，启动固定周期监督后，monitor_physics_state 在只读步观察回调中调用 supervision.poll。若周期已到，poll 同步采集监督帧；原 capture_sensor_frame_with_instances 的 CAPTURE 包装器在开始渲染前禁止回调内重入。这条路径与实际异常和最后曝光位置一致。现场回执只保留异常文本，没有异常栈；具体调用链仍需独立复现。后续修复应保留后端重入保护和监督采样语义。

原始 raw 一致性为 INCOMPLETE，原因为 partial_original_interval。保留失败回执及完整已采日志，不把此次提前停止计为成功重采。两次独立读回复得相同摘要。一次开发请求、一次复位、160 个累计物理步和五次原相机曝光。动作、远程请求、硬件、正式试次均为零。
