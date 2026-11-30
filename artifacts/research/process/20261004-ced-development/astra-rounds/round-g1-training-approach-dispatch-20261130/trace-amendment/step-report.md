# 调用者可取回的 APPROACH 证据

调用前创建单次 TrainingTrace()，将 trace=trace 传给 run_registered_approach。成功、ActionResult 首拒和异常传播后都可读取 trace.identity、states、commands、feedback、terminal 和 evidence_errors。初始 HOLD 与动作末尾 HOLD 保留原类型/序号。commands 是初始 HOLD 及后续后端命令账本的副本，applied_target_positions_rad 按原账本表示限幅后排队或送出的**目标**，实际关节位置来自 states。每个事件持有 episode_id、physics_step 和 sim_time_s。反馈记录回调尝试、返回目标或拒绝；回调没有提供曝光身份，frame_id 留空。先决条件失败时状态数组可为空。

逐步取样调用 backend.current_physics_observation()，采用实际 backend 的具名关节地址及原接触读回。左/右指顺序固定，位置为米、速度为米每秒。工件几何中心、旋转和接触对只存入开发离线记录，未进入动作决策。同步保护在一步结束后抛错时，finally 尝试记录最后实际时钟并保留原异常；若有多个不可见制停子步，跳步在 evidence_errors 登记，缺失状态不能回填。实际力矩、曝光图像身份、独立视觉合格状态没有从这些字段推断。

11 个合成场景前后在两个进程读取调用者记录，逐项与替身发令、编码器、反馈时钟对齐。fit-a、fit-b 共 2046/2026 条状态（含零点），左/右指使用可辨认夹具值。第7步保护拒绝、8步视觉首拒及未捕获 RuntimeError、2400 步超时均在记录中保留该步原 HOLD。五个前置/急停拒绝的运动命令为零。最终两份 verified 输出含每场各类记录联合 SHA256。模拟测试用独立标签 test_or_unverified_backend；原生动作、曝光、积分和复位均为零。软件记录能力已验证，实际运行能否在证据采样开销下满足壁钟仍未知。

原始两次冷读、入口、检查代码及其回执备份位于本目录 original-*。fixture-plan 登记了原观测构造器依赖私有时钟的首败和最小夹具修正。
