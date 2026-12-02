# B0 局部 NumPy 导入的探针恢复

GPT-6.2 Astra。探针安装因 observations.np 不存在而退出1，未形成探针计时。 原件 SHA256 见 plan.json。

1. 在原 .venv、固定候选树、父计划相同 CPU 和冻结 acquisition-5 上先复核输入 SHA。保留原 probe 及 AB/BA 输出。修正诊断安装器中的三个目标为 importlib.import_module("numpy") 返回的真实模块的 frombuffer、any、asarray。函数源自 validate_pair 内局部 import numpy as np。记录包版本、模块实际路径和三个原 callable 身份。只在该诊断进程及原上下文中安装包装，退出须恢复。

2. 仅以新私有目录运行原 probe 模式与预登记 1ms 正控；如现有输出根固定，仅对探针输出加新目录覆盖。记录 wall/thread CPU、三项实际调用次数、堆栈归属、退出码、两次独立冷读。按 validate_pair 栈归属排除其他模块的 numpy 调用。数组按位运算和未暴露 ufunc 时间保留在 validation 自身残差，不从对照补估。

3. 验收沿用父计划的正控、普通输出等价和五媒体哈希。受包装的三项须确实命中、未改变返回/异常且探针安装成功；保留新旧原件和实际残差。沿用既有 AB/BA，禁止重跑未插桩基线。仅改诊断脚本，无产品、原生、云调用及正式 B0 样本。新失败另立计划。
