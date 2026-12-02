# B0 登记所用 G4 场景种子与重置证据

作者 GPT-6.2 Astra。

1. 更正前一 Astra 计划对 G4 0011 的 seed 标注。generation.json.seed 与已执行计划顶层 seed 均为 2026100507，这是原协议建池/生成 seed。原始 SceneSpec 位于 execution-plan.json.row.scene，其 seed 为 2026103278，group_id 为 g-579ba1c7e10f84458b786c439c98949a，row.scene_hash 为 67d61942c4ebf34c54739850d3c0033c082857f85847bbfe2ae8ff59fdb15f47。冻结计划 config 未传 seed，原 runtime 的 SimulatorConfig.seed 默认 0；执行路径创建会话后 capture.apply_scene(scene)，datasets/rgbd/capture.py 用 scene.seed 构造 PhysicalScenarioConfig 并给 backend._rng 赋 default_rng(scene.seed)。由此区分 protocol_generation_seed=2026100507、session_config_seed=0(default)、scene_seed=2026103278、applied_scene_rng_seed=2026103278；重置与 RNG 数值来自归档源码路径，不标作物理遥测值。

2. 保持前一计划文件原字节，仅补充 B0 登记适配器和局部核验。逐次读取原池相应 assignment 的 row.scene.seed/group/scene hash，按 SceneSpec 原方法重算 hash 与 group，再与执行计划和原复位证据对账。分列可证明的 generation、config 和实际应用来源；场景 seed 排重只收录真正 scene seed，继续并行按已消费 group 和物理几何排重。禁止仅凭相同协议 seed 合并 0001–0011，禁止以顶层 seed 覆盖 row.scene.seed；若 config 或 reset 路径在不同试次无法证明，则登记 unknown 与其已证字段。

3. 0002 使用已冻结路径的 raw-observations.jsonl（SHA256 1b3331df5c368b380d39698bee9d2b642322095c014d2b66ee2cf90166deb4f7），先重算整个原件再读首个且唯一的 physics_step=0，检查 episode/sim_time、原 group/scene 及原执行计划绑定；用 object_geom_position_m、object_half_extent_m、region_center_m、region_half_extent_m 按原 fields 变换为几何排重行。保留源路径、整文件 SHA、可选记录摘要和字段来源；不用末态或虚构的 source 副本。0011 同样复核初始几何。加入负控：交换顶层/场景种子、篡改哈希、把第 1 步当第 0 步都会被拒绝；同一协议种子下两个真实不同场景均保留。

4. 确认两棵等深软件树各 185 项真实通过，输入相同的回归沿用；目录检查与本轮只读计划不等于已登记或启动原生。实施者用两次独立冷读对账字段与完整目录，核实旧两树指纹，接续父轮的首个未用场景选择和所有物理/互斥/53 来源/零云动作门；此次不重写旧计划或签名原件，不扩大八步预算或正式研究范围。

输入 SHA256 见同目录 plan.json。
