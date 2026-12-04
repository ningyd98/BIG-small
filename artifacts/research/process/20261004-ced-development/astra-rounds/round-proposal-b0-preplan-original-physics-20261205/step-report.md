# B0 计划采用前的原生采集与独立复核

原开发试次 `984583` 保留了操作分配和派生评分，缺少可复核的逐步控制和积分向量。隔离候选从普通 `_RoleBoundPilotExecutor` 和 `run_pilot_visual_worker` 接入已有后端记录边界。开发 STATIC 作业在 reset 前登记真实租约，停机后写出单独证据，待原 owner 关闭后才签出清单。旧测试按预期复现缺件。静态检查通过，定向回归 131 项通过，覆盖无原生观测时只留部分记录，以及已有动作正常返回和抛错时的栈行为。四次断网预检分别保留角色配置、解释器隔离和两处历史资料读取失败。补齐已核对的原路径只读输入后，两次预检逐字一致。

新试次 `984585` 与 4,851 份历史几何比较。最近轴向间距 2.328 mm，超过登记的 2.000 mm 下限。正常 worker 在软件 EGL 和独立网络命名空间中运行一次，保留原 120 秒作业、10 秒方案和 5 秒复核边界。同代 GPT‑6.2 Sol 角色的 15/5/13 项源码摘要和原名义回执全部复算通过。业务产生一次本地 PLAN 尝试，确定性输运在发送前超时，无供应商传输和响应。系统调用记录无 IPv4 或 IPv6 网络套接字操作。

| 核验 | 实测 |
| --- | --- |
| 原始采集 | 1,582 条后端边界、391 个积分步、391 条对应控制、5 次采集 |
| 终态保护 | 第 391 步接受 `hold_current_joints` 和 `emergency_stop`，急停锁存。第 392 步控制未积分。零普通技能和原 PLAN 采用 |
| 最终放置 | 物块几何中心距目标区中心 299.5 mm，区外，稳定放置 0 秒 |
| 原件复核 | 两份独立只读 SQLite 副本的结果逐字一致。八个修改副本均拒绝，包括移位控制、跨 owner、伪采用和伪急停 |

用 `scripts/read_b0_preplan_originals.py --case <case> --runtime-copy <sqlite-copy> --source-root <source-root> --out <new-json>` 重算。原运行入口、具体参数和字节存档在私有 `cache/research/proposal-all-tests-sol62-20261130/b0-preplan-original-physics-20261205`。新清单状态 `COMPLETE`，作用域 `OBSERVED_PREPLAN_SOURCE_ONLY`。普通 v3 仍如实登记 `UNBOUND / INCOMPLETE`，正式 B0 新增 0 组。 [源、运行与复核指纹](verification.public.json)
