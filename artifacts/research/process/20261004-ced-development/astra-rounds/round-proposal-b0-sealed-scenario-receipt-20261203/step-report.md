# 密封加载试验的场景回执

第二次普通进程在真实场景和角色来源核对后，因场景 dataclass 没有 model_dump_json 而退出 1。该进程未生成场景摘要。[原始错误](evidence/first.stderr.txt)

后继只修正回执表达式。真实场景的八个字段中，两个 Pose 字段以其原模型接口转成 JSON，独立两次编码一致，非有限值负控被拒绝。场景 XML 与冻结原件一致。普通和密封兼容进程均得到同一场景与 XML 摘要。[Astra 计划](plan.md) · [双冷读](../round-proposal-b0-sealed-import-runtime-20261203/sealed-import.public.json)
