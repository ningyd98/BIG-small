# B0 固定周期监督采图重入已复现

原计划登记后，持久路由签发首次 REOBSERVE。本次从第 158 步推进到 159 步；第 159 步已计入实际物理日志。现场异常栈显示只读物理观察回调同步调用 monitor_physics_state → PeriodicSupervision.poll → capture_supervision_frame → VisualRawRecorderV3.capture → capture_with_instances → 后端 CAPTURE 包装器。该包装器的首项保护抛出 RuntimeError，原生相机尚未开始曝光。两次独立读回将末七个栈帧逐行绑定到已核对摘要的源码，并与末步和相机日志闭合。

这次触发的是固定周期监督采图。负责业务重新观测的外层 recapture 当时还在等待单步推进返回。修复位置应是监督采图与每个已完成物理步之间的调度，必须保留同一 owner 线程、原周期合并规则、每步抓持及取消检查、原实例采集记录和回调内禁重入。业务重采和监督帧各自有不同的采集归属，两者均需独立核对。

一次开发复位、159 个物理步和五次曝光，最后曝光在第 158 步。没有登记后业务新帧、动作派发、远程请求、硬件或正式试次。原始 raw 状态为 INCOMPLETE / partial_original_interval。前轮与本轮失败均保留。
