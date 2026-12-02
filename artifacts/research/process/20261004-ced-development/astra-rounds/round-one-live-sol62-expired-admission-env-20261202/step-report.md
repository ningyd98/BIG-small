# 单笔真实 Sol 请求的原环境准入

首次启动在 `load_planner` 返回前触发 `SINGLE_CLOUD_REQUEST_NOT_ADMITTED`。当时既无付费占槽，也无原始传输或物理试次目录。原失败日志保留。[首次启动错误](initial-paid.stderr)

两个同宿主、禁止网络的独立控制进程使用同一真实模型配置。付费开关未启用时原准入拒绝，启用时原准入通过。模型、官方端点、快照摘要及原生成参数 `low` / `4096` 在两侧一致。只为新付费子进程恢复原开关，实际只发送一次。[无开关对照](admission-unflagged.public.json) · [有开关对照](admission-flagged.public.json) · [Astra 计划](plan.md)
