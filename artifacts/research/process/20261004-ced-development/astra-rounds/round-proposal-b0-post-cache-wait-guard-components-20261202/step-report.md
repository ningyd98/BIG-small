# B0 WAIT 剩余开销的原件读回与属性对照

2026-12-02 · 本轮先核查原生时标及已关闭 SQLite 的软件对照

从 984568 冻结原件逐调用重算自身墙钟。18 次 `_validate_role_sources` 总计 145.251 毫秒，这个端点涵盖完整角色验证。10 次 `_VisualEpisode.check_active` 的其他活动检查为 115.462 毫秒。18 次 `_read_lease` 自身 60.366 毫秒，两次 WAIT 归属检查自身 53.905 毫秒。34 次后端操作通知自身 87.016 毫秒，包含原记录回调。74 次真实 SQLite 读取自身 11.561 毫秒。已归类数值按自身时间记录，八个逐步区间仍由其他活动检查居首。

两个独立进程分别读取冻结原生行和新建的合法软件小行，交替安排两种顺序。每个属性各测 12 次原调用和 12 次带 `_load` 计数的原调用。原生行 1,085,601 字符，小行 10,308 字符。`definition`、`definition.digest()`、`episode_id`、`revision`、`terminal_reason`、`verification_state`、`pending_claim_id` 和完整 payload 的每次观测均记录一次完整 JSON 解码。

原生行两组未插桩对照中，`definition` 的中位墙钟为 2.320、1.186 毫秒，`definition.digest()` 为 2.522、1.252 毫秒，`verification_state` 为 0.890、0.863 毫秒。两组均证明小字段走完整文档解析，耗时分布有差异。该数据来自同一已关闭归档行，现场时序中的 `check_active`、租约、角色和回调的进一步细分仍待专门验证。本阶段没有修改产品，也没有新增原生步或云调用。[原件端点与两次摄取回执](projection-readback.public.json)
