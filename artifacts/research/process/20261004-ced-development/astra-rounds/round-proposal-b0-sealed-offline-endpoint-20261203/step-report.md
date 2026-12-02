# 密封加载试验的离线端点

首次普通进程将冻结端点中的 f-string 交给 literal_eval，因表达式类型不符退出 1。两个独立进程已生成逐字节相同的源码 ZIP。真实请求、任务和物理步均为零。[原始错误](evidence/first.stderr.txt)

新私有入口按原文件 SHA256 和三个精确常量的表达形式读取端点。实际报告的端点指纹与原版本一致。五个离线反证拒绝重复声明、多目标赋值、格式转换、额外表达式和错误路径。修正后的端点守卫贯穿后续试验。[Astra 计划](plan.md) · [总回执](../round-proposal-b0-sealed-import-runtime-20261203/step-report.md)
