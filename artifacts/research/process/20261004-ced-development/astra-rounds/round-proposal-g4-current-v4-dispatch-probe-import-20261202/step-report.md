# G4 普通调用转发复验

首个 CPU 诊断因相机类名写成 `MuJoCoCamera` 而退出 1。改用冻结源码中的 `MuJoCoRGBDCamera` 后复验通过。未附带训练计量对象时，渲染替身的正常与异常路径各调用一次，并分别返回原对象、传播同一异常实例。未附带训练上下文时，`approach` 将动作名、目标和全部参数原样传递给一次 `_move`，进程未加载 G1 训练调度模块。此次调用使用 CPU 替身，物理步为零。[初始导入失败](evidence/original-import.stderr.gz) · [复验回执](dispatch.public.json) · [Astra 计划](plan.md)
