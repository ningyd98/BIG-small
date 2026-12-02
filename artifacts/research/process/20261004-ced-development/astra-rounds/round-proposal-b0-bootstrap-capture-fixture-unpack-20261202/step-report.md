# B0 严格重放回归的夹具收尾

2026-12-02 · 软件对照

首轮回归将 `advance_capture` 的 `(record, observation)` 返回值一起传给后续 PLAN 请求，九项在夹具准备阶段报错。按既有函数返回契约只传入 `record` 后，未修改的产品基线通过八项，剩余一项准确复现两次真实 SQL 读取触发两次严格历史重放。首次错误和原测试文件的摘要保留。[两轮 JUnit 摘要](verification.public.json)
