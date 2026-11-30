# G1 训练曝光借用及其适用边界

基线 68e5e41a。计划先于修改，冻结摘要见 plan-freeze.sha256。预登记的初步假设经源码核实有一处修正：dynamic_vision.Episode.execute 调用 capture(PRE)，但真实 ClearanceEpisode 的父类 GuardedClock.capture 对 PRE 复用上一时段的 retained frame，没有另曝光；其 FEEDBACK 过去确实直接向 backend 要图。此前训练叶节点要求两个执行体系已共享同一 PRE 和独立光学闭包，单独的 collection 执行器不产生该闭包。普通 recorder 的 captured_feedback 只保存 RobotState，不包含七轴、两指和曝光时相机运动学。

本轮在训练测量合同的 native recorder 采集处复用原 ClearanceEpisode 的机械编码器实现，每次测量曝光把七轴 q/dq、双指位置/速度、TCP、相机编码器位置和相机时钟写入该 acquisition 目录，并随当前像素对象与 acquisition token 缓存。读取走原 captured_feedback 新鲜度、时钟、所有者验证，不触发采集。借用 PRE 必须是 GuardedClock 已保留的相同对象，同一 worker/lease、原合同、job 与该槽；FEEDBACK 沿原光学采样/Shield/check_current，唯一计划的曝光改走同作业 recorder。通过 gate 后逐项核对原事件的帧摘要、时钟和曝光编码器，原计时起点至核验须小于 100 ms。现有时钟、重复帧拒绝、100 ms、物理保护及拒绝后停止均保留。训练叶节点在识别光学闭包前登记本次 native PRE 的 acquisition、帧、标定版本、步、作业、租约及 binding。

两份预登记 dense-fit 的封存索引均有 0 条 APPROACH。按预案各取首个归档阶段 GRASP/PRE，两者均在第 1272 步。两个独立进程从 SHA 绑定的 gzip 重建 RGB-D，使用冻结的 marker 与光学身份/姿态代码核对像素、标定及曝光机械数据，均读得 id8_opposite_edges。文件级 SHA、原路径、frame_id 见 cold-1.json，两次读回相同。该帧证明旧训练档的像素与光学读入语义，同一新作业的 lease、APPROACH 准入、真实新 feedback 均未测。实验中传给匹配函数的事件行明确由归档编码器组装，仅验证字段匹配。

65 项软件检查通过，其中本轮 6 项。包含错像素、同值不同 PRE 对象、错步、过期、跨作业/租约、重复帧首拒、替身 recorder 恰一次 FEEDBACK、零次 PRE 采集及当前采集被替换时的拒绝。原路由回归检查恢复 sample 和停止。夹具曾因未附 live.backend 在预期重复检查前失败，原始回执及最小勘误均保留。

**实际边界**：原 ClearanceEpisode.__init__ 仍会创建 RegisteredAssemblyBackend、robot 和 RecordedExecutor。其 action_clock 在 RecordedExecutor.execute_attempt 入口登记；collection 的 execute_measurement_step 已进入另一个 SkillExecutor。原传感路径现可借用已有 recorder，但没有现场构造能把同一 original/current、上次末帧、clock、certificate 和原 OpenCV closure 装入后者的一次执行 span。若直接嵌套 Episode.execute 会再次发令。仅有已封存帧、机械状态或一份读回凭据均不能补齐这些状态。后续应从原 Episode.execute 提取「原 PRE admission + reference + feedback closure」的非派发部分，并与原 RecordedExecutor 的 clock 生命周期共用同一个 dispatch；仍需同次 reset/场景/标定、当前签名与执行授权。本轮没有实例化现场 owner 或签发许可。旧代、prepare-only、真实作业、采集、复位、积分和 B03 均未动用。
