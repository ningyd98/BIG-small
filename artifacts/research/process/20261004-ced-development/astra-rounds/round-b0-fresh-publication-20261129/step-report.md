# B0 新会话跨过发布边界

原 SQLite 所有者真实采用计划，产生两条 publication、一条 supervision、一条 verification route。冷读 events.sqlite 的 route payload 与运行回执逐字段一致。首次 CLOUD_RETURN 的原门给出 UNKNOWN，理由 identity_or_sensor_unknown，路由记录 STOP，路由理由为 frame_ttl_expired。几何误差和运动速度上界均为空，未放行动作。

一次开发会话完成 120 个安定步，曝光时钟分别为 0、120、120；使用一次本地语义响应，无远程传输，无控制命令和正式评分。所有原始成员摘要见 results.public.json。阶段结论是修复在新会话生效，动作证据仍需独立攻关。
