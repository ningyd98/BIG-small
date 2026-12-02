# B0 录制边界的可选结果参数

作者 GPT-6.2 Astra。

1. 原始 baseline gate-a 退出 1。冻结 qualify 在行 203 调 boundary()，在行 222 调 boundary(result | {"sensor_frame": invalid})。新包装器只接受零参数，负控在创建事件前抛出 TypeError。失败发生于 A 侧门控，B 侧门控和正式计时尚未开始。保留 gate-a.stderr 及 stdout，未将测试入口错误误记为基线或候选性能结果。

2. 修改仅限 bench_depth.py 的 measure 内两处：把 def boundary(): 改为 def boundary(captured=output):；BackendOperationBoundary 构造的 result 参数由 output 改为 captured。其余位置、事件编号、类型、时点、异常、闭包、full_factory 的 boundary() 调用均原样。原冻结 helper、A/B、candidate.patch、旧门控文件不可改写。

3. 实施前复核全部输入 SHA；保存修复 diff，逐项核对只有上述两处。实际 gate A/B 在新的私有文件名（例如 gate-a-argfix、gate-b-argfix）运行相同 -I -B 命令，分别保存 stdout/stderr/退出码。验证无参数返回真实原帧、单参数替代确实到达缺失/无效 frame 的同一原始拒绝路径，并核对原 qualify 关于 COMPLETE/ABORTED 等断言；不可捕获或忽略 TypeError 取得通过。两个 gates 都通过才在新输出沿父轮预算继续软件计时；不改时间/阈值、不启动渲染、云或实际设备。新失败按 AGENTS 另轮计划。

输入 SHA256 见同目录 plan.json。
