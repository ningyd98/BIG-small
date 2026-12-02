# G4 FK 与原始 TCP 时刻核对

2026-12-02

使用项目冻结的 MuJoCo 模型对三组实测关节位置做静态计算。同行与原 TCP 的最大差异分别为 17.934、12.222 和 31.676 微米。沿前后平移一步会放大误差，三个对照均未通过原定精确一致性门。原始 TCP 和记录的终态角度保留为实际观测，动态 FK 时刻及其姿态和 Jacobian 派生量标为 `UNKNOWN`。未改变仿真、控制器或正式判据。[候选时刻对照](epoch-candidates.public.json) · [初次断言失败](evidence/original-failure.stderr) · [Astra 计划](plan.md)
