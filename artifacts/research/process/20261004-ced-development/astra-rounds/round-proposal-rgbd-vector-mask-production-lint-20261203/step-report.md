# 深度校验的基础安装异常路径

按原计划应用冻结补丁后，Ruff 首次以 `B904` 失败。旧补丁在处理 NumPy 导入失败的 `except` 内抛出坏深度错误，会将导入异常附到深度错误的上下文。[首轮 Ruff 原始输出](lint-first.stdout)

Astra 复核后，`except` 只处理 NumPy 是否已安装。深度检查移到该分支外，坏深度继续返回原错误且无导入错误上下文。缺失 NumPy 子模块时原异常仍传出。Ruff 检查与格式检查通过，真实无 NumPy 环境对照得到相同的观测与掩膜字节。[Astra 修复计划](plan.md) · [软件复验](../round-proposal-rgbd-vector-mask-production-20261203/software-verification.public.json)
