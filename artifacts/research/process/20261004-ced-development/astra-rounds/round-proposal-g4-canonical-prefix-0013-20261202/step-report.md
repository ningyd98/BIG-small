# G4 原池第 0013 槽实跑与停批

原入口预检合格后，以 H5 和原 200 条池消费第 0013 槽一次。该槽判为 FAILED，批次停在此处。原池共 13 条已分配，7 条 PROVEN、6 条 FAILED，187 条未分配。0014、0015 未启动。正式在线 G4 累计 0/200。

原许可测试实际确认旧登记表拒绝，再通过 11 项发令约束测试。双入口隔离审计复核了 4 份许可、4 个启动导入和 3 个读回导入。完整收集 347 个节点。首次指定回归在 MuJoCo 上下文创建时 SIGABRT，中止前已有一个失败标记，原件均保留。按同 120 个节点原序在软件 EGL 环境复跑，120 项全部通过，耗时 202.88 秒。[输出固定](../round-proposal-g4-0013-test-output-anchor-20261202/plan.md) · [导入与收集](../round-proposal-g4-0013-test-import-and-collection-20261202/plan.md) · [双入口静态检查](../round-proposal-g4-0013-audit-layout-20261202/plan.md) · [原崩溃与 EGL 复验](../round-proposal-g4-0013-regression-egl-20261202/plan.md)

生产者退出 3，两次原冷读均退出 0，回执 SHA256 同为 bd8629b632f1f47247aa62fe292694fa1341fb3ae5f5bf123e8f13dde09ff3ed。接近动作执行后超时，末端离动作目标 89.052 毫米。独立安全窗检出右指硬限位违规，末态夹爪打开、物块仍在目标区外。[动作与末态复算](../round-proposal-g4-0013-dispatch-readback-20261202/step-report.md)
