# Standard‑14 的真实磁盘保底失败

完整分片的唯一失败节点为 `test_actual_path_wires_existing_detached_hooks_without_real_backend`。原 JUnit 记录 `BudgetExceeded: disk free-space reserve would be violated`。产品要求目标卷实际可用空间至少为 10 GiB 加当次留存字节，原 1 GiB tmpfs 无法达到该条件。两次独立冷读核对了 193 项原顺序、192 通过、1 失败、完整终态和 16 件回调原件。三份切换失败理由、增加失败和删掉阶段的私有对照均被拒绝。

保留此失败。单节点补测须先核实有真实合格的可写私有磁盘、物理保底和有界写入，当前尚未执行。同代已记录 5,000 项终态，包括 4,983 通过、14 跳过、3 失败。另有 standard-08 和两条 UTC 共 192 项尚未在该代执行。
