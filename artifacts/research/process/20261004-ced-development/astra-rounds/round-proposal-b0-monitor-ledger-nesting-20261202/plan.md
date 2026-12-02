# B0 冷读器的嵌套边界和 WAIT 对齐

作者 GPT-6.2 Astra。

1. 原始 cold-a.stdout 的实际文件名为 cold-a.json（空文件）；stderr 指向 read_native_monitor.py:153，首次相邻配对即失败。两个原账本各 522 条，261 个分配 ID。完整 RESET 可包含真实采集；源码 reset 在返回前调用 _update_sensor_frame。真实开头是 RESET 1 BEGIN(step0, episode=null)、CAPTURE 2 BEGIN/END(step0,新 episode)、RESET 1 END(step0,新 episode)。只对这一可证复位起点允许 null。其余非复位条目及复位结束均严格绑定该 episode、正确成功状态。

2. 限定修改独立 read_native_monitor.py 的账本重建与 WAIT 选择逻辑和就近纯内存反证；原测量和原计时分组不改。先复核本轮与前轮全部输入 SHA。按原日志次序做 operation_id 索引和栈：首见 BEGIN 顺序与分配 ID 一致，保存原索引；相同 ID 唯一 END、类型一致且对应栈顶；拒绝缺失、重复、交叉、未闭合、调换类型/episode 或错误记录。分别保留按开始顺序的配对、实际通知顺序及完整层级。不能按结束排序或将重复采帧合并。

3. 用登记首末步 120/128、八个 marker、唯一 backend.step span、当前源码 step 内 _apply_control → _advance_observed_physics_step → observer → _capture_completed_physics_step 和批末 _update_sensor_frame 重建 WAIT。在原始通知顺序找唯一满足全部条件的连续 17 个操作：对 s=121…128，CONTROL(s−1,s−1)，PHYSICS(s−1,s)，末尾 CAPTURE(128,128)。源身份、类型、阶段和序列全匹配；先前两个 CAPTURE(120,120) 排除；拒绝多重候选、插入或遗漏。通过算法后以冻结现场 ID 交叉核对，两个账本均 243/244 为 WAIT 前采帧、245 为首个 CONTROL、246 为首个 PHYSICS、259/260 为末步、261 为末次采帧；不得硬切尾部 34 行或仅凭 end_step>120。

4. 逐条将 8 组原始 4 个 CONTROL/PHYSICS 通知绑定 step 的 32 个有序 emit 子跨度及每步后续 monitor/checkpoint，将末 CAPTURE BEGIN/END 绑定 _update_sensor_frame 的两个 emit。全程 4 个实际 CAPTURE 操作和 5 个 acquisition 延用既有证据追溯，含原始和派生帧；核对每个标定、32/2 分布、全部 wall/CPU 与原始文件摘要。遗漏首 CONTROL、采入前置 CAPTURE、误报步 s 为 CONTROL、交换/删除一个通知、交叉 END、错误 episode、重复 ID，以及移除末 CAPTURE 的内存副本都须被拒绝。保留嵌套 RESET 阳性控制。不要改私有源文件构造反证。

5. 新日志例如 cold-b/c 各从独立进程读取相同两份原件，断言退出 0、输出非空且字节相同，再次核对 frozen inputs。原 cold-a.* 保留。记录本次跨两套观测的一致性和原计划的计时/归属边界；修复仅恢复数据结构解释，无模拟器、云、运动、权限或正式计数变更。如果出现与既有证据不同的新根因，保存原始失败并重新规划。

输入 SHA256 见同目录 plan.json。
