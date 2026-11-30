# 正常 B0 首步两项原生证据的开发计划

规划模型 gpt-6.2-astra。输入以 plan.json 所列字节为准。

## 已复核首拒与能力

当前应用无 native_calibration_sources.json，且其路径未纳入当前角色的 device source map。NativeCalibrationSource.from_application 要求该路径随实际 RoleRuntimeBinding 的应用来源重算登记与独立采集目录；普通 Python 对象、回执或配置数值不能构造权威。实际 run_worker_online 先进入 CLOUD_RETURN 再 prepare_worker_step；当下尚无该步的真实落地身份。worker_dispatch_guard 和 require_native_action_evidence 两处都重新取得原生 action contract；后者总提供空几何与未来运动界。真实旧开发样本已有0.1 mm轴深界、工件可见且可达，MOVE_ABOVE 在5s/10mm合同仍因这两项为空而拒绝。四槽 wire 成功不补这两项。

## 直接提供的边界

现有 estimate 可以复核实际 role、owner、校准 registry/catalog、几何模型、完整动作时域、策略及量化支持；只有全部条件匹配才可能给几何半径。未来量对严格定义的固定命令世界坐标可给0且单位为每仿真秒；该事实既不保证工件不动，也不适用于接触参考。原 _CONTACT_SKILLS 将 MOVE_ABOVE、APPROACH、GRASP 列为活动工件参考，对这些即使误差标定成立也返回 mutable_contact_future_motion_source_unavailable。原普通 validator 以证据年龄+真实合同的完成时域计算 e+v*dt；独立 D 时钟/TTL 与 S 动作时域必须明确、量纲统一。describe_native_action_timing 明确只给描述性数值，不授权未来 D 界。结论：目前不能用现有已登记原生输入直接让首步获得两项证据。

## 阶段一：可实施的免费上下文接线

优先为原 worker 的第一个 CLOUD_RETURN 开发同一次观察、同一已返回 draft 的只读 grounding 准备与真实 owner/context 对齐路径。先在 CPU 夹具重现 CLOUD_RETURN 无 grounding，不执行任何输出动作。用已有 prepare_worker_step 的纯准备部分或拆出其真实投影；验证身份、step、合同 hash、episode、当前 command_seq、frame/checksum、calibration、role、时钟、策略直至 PRE_SAFETY/PRE_SKILL/dispatch。现有准备若会推进队列、改变 seq 或重签合同，先证明严格等效或停止；绝不跨阶段复用失效证书。以新鲜同源实际证据为唯一输入；调用者不能提供 VALID 或界值。负控换帧/目标/角色/故障时间、未来观测混入、旧 owner 重放及缺 catalog，应在实际调度前拒绝。

## 阶段二：能否构造动作几何半径

离线盘点已冻结独立 calibration、原 worker 点/面估计、真实目标定义和末端执行偏差原件，按 native geometry/calibration 原 factory 的字段与支持域逐项比对，核动作/相机姿态/场景、独立组及 held-out覆盖。把轴深误差、射线反投影误差、像素身份/遮挡、TCP参考转换与动作完整末态误差分别量化，不能只用0.1mm或当前误差当全时域半径。符合现有 estimator、角色及计划且独立校准充分时才设计应用正式源索引及运行时工厂，封存 off-domain UNKNOWN。若校准偏向标记而正常 B0 走未标记 OpenCV，留域外，不能把 G1 或旧开发标记装到 B0。当前实现不改角色 map；下一轮若新增源/更改设备指纹，必须声明四槽名义证据对新指纹尚未建立，不能偷换来源。

## 阶段三：首步未来运动的独立证据

取 frozen selection 的实际首个接触参考、全时域、场景/网络扰动和可感知状态。把静止命令坐标、已见轨迹、未来工件运动三者分开。对固定命令参考做正控，对接触参考仍 UNKNOWN。优先验证能否从研究允许的外生扰动合同与可证的本体/环境约束推得同域全时段上界；频率、观测过去速度、标称静态标签、有限训练最大值、模拟器真值或预算均不提供未来硬上界。若只能在受限静止非接触域证明，报告覆盖的动作与分配，原480项不删；若无可证组件，列明需新增何种经用户认可的活动目标预测统计合同/独立参考测量或研究域定义，不能擅自改变原10mm阈值/5秒时域或以0补缺。

## 阶段四：正常入口软件验收

以现有冻存像素和本地语义/受信的实际 owner 复算；CPU 合成双证据正控仅验分派，正常缺界/错域仍拒。独立读回同源 reference_digest、几何半径、速度上界、D/S单位、时间范围及残余裕量；仅真实合法证据可单独改变对应当前动作结果。确认首次有效证书也必须在后续三道真实边界独立复核，并保留截止、预算与安全停止。软件独审后单列能否申请下一独立真实开发切片。若需新增采集或改研究协议，原计划本轮停在缺口，不得发起480批。

## 额度与边界

下一阶段以原件只读回放与CPU开发为主；真实发送、付费、曝光、仿真、真实执行、硬件及正式均0，无服务凭据。当前 R&D 不以补摘要名单作完成。按每阶段先原始失败与计划、CPU RED/GREEN、首个差异和独审，新增/计划外根因先复核再改。同阶段的正常接入仅限经证实的来源；需新证据或协议先回用户。
