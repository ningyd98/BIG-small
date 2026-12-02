# 名义 Sol 探测的辅助账本读回

2026-12-02 · 只读验证

第一次辅助读回错将账本当作独立的 `costs.json`，触发 `FileNotFoundError`。外层 shell 记录的退出 0 来自后续存在性检查。原错误与原探测均保留。依据本轮 Astra 计划，辅助读取改取现有 `attempt.json` 内的 `cost_ledger`。

从探测原件发起两次独立读回，输出逐字节一致。四条回执各有 777 tokens，共 3,108 tokens。提供方未给出费用金额。本次纠正的新增云请求为 0。[读回摘要](readback.public.json) · [四条回执](../round-proposal-b0-postfix-native-throughput-admission-20261202/nominal-role.public.json)
