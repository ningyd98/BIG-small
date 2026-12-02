# 回环隔离中的软件 EGL 复验

旧测试环境在创建 EGL display 处触发 SIGSEGV。后继在同类无外网命名空间清除旧 EGL 平台与厂商覆盖，从目标环境重新枚举出唯一的软件设备。实际最小上下文和 MuJoCo 相机均绑定设备 2，返回 llvmpipe。640×480 标记复验使用独立后继，当前相机预检为 320×240，RGB、深度、实例三遍状态一致，零物理步和控制命令。原先崩溃的单测试通过，原两个回环精确节点也通过。[Astra 计划](plan.md) · [驱动、相机和诊断回执](verification.public.json)

完整统计覆盖原 283 个唯一节点的 setup、call、teardown。238 项通过，45 项未通过，均来自标记关联和范围测试。两个文件的相同拒绝表明其冻结登记绑定需要复验，驱动测试已通过。原失败保留并进入下一轮。[来源登记修复计划](../round-proposal-rgbd-vector-mask-marker-registry-20261203/plan.md)
