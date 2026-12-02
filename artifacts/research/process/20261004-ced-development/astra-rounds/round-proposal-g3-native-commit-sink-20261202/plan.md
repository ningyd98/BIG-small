# G3 原始门调用的提交证据采集

GPT-6.2 Astra · 59fbb62bdfd8596ac81bd8190797d940c78de3d8

## 现场与两条路线

当前树无 scripts/graduation，真实历史采集根为 /tmp/bigsmall-g3-source-IDgFt5；已对 runtime-tree-manifest 逐一核对 dynamic_vision.py、perception_io.py、proposal_translated_cases.py 三个真实文件。原 translated P/N 的2.677/3.356ms只括住调用；注册 PRE 调用 evaluate_registered_conditions_v2 自有 now，不能把其时间当作当前树 validate_evidence 或最终派发时刻。A 路为当前 run_visual_episode 产品入口：先可实现软件并证明可达，启用 OPENCV 与真实 role binding 才经过原生 evidence gate。普通 smoke/planner 不等于真实 worker，只有存在 worker_runtime、真实 grounding/claim 才会进入 worker_dispatch_guard。B 路为冻结毕业收集器：现有可观察真实 MOVE_ABOVE，但沿其独立 registered/guarded_clock 路径；原件不能修改。只可在新导出/新 manifest 新注册的开发副本于其自身实际 validator 取时处记录，样本标记精确的毕业边界；不当成 A 路运行。若 A 的模型/grounding 或授权边界不能在新开发夹具合法满足，不以 B 替代 A 的物理证明。

## 精确接线和时钟

给 run_visual_episode(planner,robot,capture,policy,*,commit_evidence_sink=None) 与 _VisualEpisode 初始化加可选只写能力。现有四位置参数调用兼容；sink 不进入 role policy/hash、planner 输入或路由返回。只在 require_native_action_evidence 的原 validate_evidence 及 worker_dispatch_guard 最终原 validate_evidence 同步采样。前者复用原 now，后者在其原参数求值位置仅绑定一次 now 并传同一对象给 gate 与事件；启用时用 monotonic_ns 在该 UTC 读取前后作时钟区间，保留原瞬时UTC，不能用之后的日志时间。使用已创建且确实传入的 online、action、校准、contract、step 和 verdict，禁止再次 get_state、tracker.facts、相机、时钟来重造输入。普通 gate 原本为 snapshot/事实可能两次读机器人；本轮不合并。worker 的 action 特别使用 original.requirements，不能用裸 native_action_contract 取代。记录 job/run/episode、角色 hash、计划/command_seq、真实动作含参数单位、step_id、校准、有效期、frame/checksum、现成上下文/grounding/checkpoint hash 和真实调用序号，缺无法授权的字段显式标未证。

## 动作边界与交付

execute 有 PRE_SAFETY → worker刷新/guard → shield可能限参 → PRE_SKILL → worker刷新/guard → check_active/role → EFFECT。两处 worker_dispatch_guard 传清晰的调用位点，含重试、重新观测、重复 step 的序号；CLOUD_RETURN 另记。预登记选最后一次实际 PRE_SKILL 判定及适用的 post-refresh worker recheck，不事后挑 VALID。拒绝/未进入/无派发也登记；guard commit ≠ actuator dispatch，另以已经存在的 ACTION_STARTED、真实命令或终止事件复核，不从事后动作生成盲包。写入时把原始输入不可变地拷贝/序列化，append-only 排序、独占新目的、原始字段白名单和哈希链；方法私有输出和 truth 分开。不要在最后 guard 通过与派发间引入可阻塞磁盘I/O，采用有界仅追加的进程内收集及结束后的独立落盘；不存在可靠落盘/溢出/写失败时该机会来源失败，保留已执行真实动作，绝不二次发令或重试动作。若需崩溃可恢复则只承认已持久化封存且有终态关联者；不宣称总能存盘。限定收集成本/最大记录，避免延迟破坏期限；启用后以真实时钟统计并保留超时。无 sink 时不新增任何时钟/IO/状态查询。

## 软件 RED/GREEN

先 RED 从 run_visual_episode 正常入口传入 sink 并捕获两类 gate，比较原 validate_evidence 收到的 UTC、snapshot、action、校准/上下文与所封存值。分支覆盖 OPENCV/非OPENCV、真 worker 新旧 grounding、限参/换帧、PRE_SAFETY 和 PRE_SKILL、失效/UNKNOWN/重观察、取消/租约丢失和过期零派发；冻结时间点两侧、慢/满/失败 sink、重复 output、防 oracle字段/写错角色、异进程混换 command/frame 等均核对。原有 counter spy 或透明 fake 只用于软件分支；另做真实 SQLite writer/worker 夹具及 originals source/guard test。有/无 sink 的状态、真实 guard 调用顺序/次数、选定 now 数量、技能调用数与安全停止一致，方法可见字段只含协议允许的原 RGB-D 和动作。若条件依赖未授权机器人自身状态，不将整份 snapshot 给盲方法，保留 UNKNOWN 或说明该原始契约不能作忠实盲回放。只修改 execution 接线与最小 recorder/binder、新定向节点；冻结的旧采集器、T8a、正式门保持原义。

## 后续可实际执行的开发窗

先登记 isolated run 与导入清单，select 同一未用 translated 安全初态的 P/N 两独立复位、每槽最多一次、原顶视/标记/控制器/持位/急停。软件命令 .venv/bin/python -m pytest -q tests/test_native_commit_evidence.py tests/test_fixed_opportunity_replay.py tests/test_visual_worker_runtime.py（第一个为拟新增文件，执行前逐节点核实软件范围）。先用真实入口配置 dry binding 输出 branch/evidence source 来源，新启动器必须调用当前 run_visual_episode 且 collector 只是旁观；没有绑定、合法模型来源或到达路径的证明则停在软件，不能从旧主分支或 T8a 补任何时钟。只有路线、无并发 renderer/CPU 竞争、磁盘≥旧配对两倍、动作/来源及身份排除预检通过，才能新开发运行，单 renderer、180秒/槽、零真实硬件；本轮不预算新云调用，不替代原 planner 动作。P 即时、N 实际等待5秒门外并记录原UTC，10秒云/5秒本地不变。方法两独立最小权限进程 B3/JOINT 固定同一 native MOVE_ABOVE 候选/契约/盲输入 hash，原 v1 MOVE_TCP CLI 不准强转。封存后独立读 physics/光学与实际动作反馈评分，原标准 UNKNOWN 继续 UNKNOWN，软件、冻结副本开发、当前产品实拍三种结果分别报告。缺已验证 FINAL/正式来源则正式计数零。

## 输入 SHA256

- a5641b9878b777093f5e618ff0930a56832a62bc78cb5b0a1d50949ca63bc8bb  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-native-blind-source-20261202/plan.json
- 777520f24776ff2d1ffb199b82b8617284986be8e69437ce2cb9857f2d9be437  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-native-blind-source-20261202/history.public.json
- a7cfccce2f87e6718039f77c66dc393dfd1101cc1a852566f6ff8ac3b2fd2ff5  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-native-blind-source-20261202/bind_native.py
- 3926212b616503724ce59d548ab67d69454808548eb381f491d33580e7a555e9  src/cloud_edge_robot_arm/vision/execution.py
- a122df9e5e4edba513a96abeed46b3b1d9f3dff13a51df5d56cfd63388591edc  src/cloud_edge_robot_arm/vision/action_evidence.py
- cb46973249c6bc122b45c33bdcf5ba92a3caa84682f174d9f3dff84f47dc3f39  src/cloud_edge_robot_arm/edge/evidence/conditions.py
- cb71ee7c8e05bdb751b34ce6be17c0c7fa29d7cd20fa557b240592d426552674  src/cloud_edge_robot_arm/edge/evidence/validator.py
- 81dd1d02e4b264adba731eec07d6921042f933b795af4e68726e29f03b7ee3e2  src/cloud_edge_robot_arm/research/pilot_worker.py
- 65fc357b187eb621a928c3e610fe57c1bcf4696729cb082e331aad90d5637edd  src/cloud_edge_robot_arm/simulation_runtime/worker.py
- 7d977bf5e51cd113ecff3fc9660eac2d9cee73d09825e918ba0acad039872ccf  scripts/run_rgbd_pilot.py
- 80f11894799187022734016061f805ebaa381957cee6dc3f9c5edf3953697e02  scripts/run_rgbd_smoke.py
- 02628e1ede876c6b04fc2940111436b35113eb9d19dffb7312af494713d87964  scripts/run_rgbd_gate_replay.py
- 82b304eb02a7c309bac758ad33c6c264553324aada335d158a8be957c418d1c8  tests/test_fixed_opportunity_replay.py
- e2c0e9db9aec5426997bd2c615f1838c7625452446e8400319cc266269987de7  tests/test_visual_worker_runtime.py
- 64ee720086cdf5f4e48321d4c0f02f84aa500d7e980a7510ce3d5f76b687dd89  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-common-method-development-20261201/capture_opportunity.py
- 4120979e0cce5558526f8f4d0dcc5f831eb7eac8c983ec4a9e935837a420b3b4  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-translated-marker-pair-20261201/translated_pair.py
- e98ef3a701207ee42e6f1c55bfbbbeb4facfdf35fb9a1c0d4bcf652792233283  cache/research/proposal-all-tests-sol62-20261130/g3-common-method-development-01/runtime-tree-manifest.json
- 547e0ba856fbc5f7fb8ec0bfa40e0f5e06be1ac14344e181555df9545cfec57c  cache/research/proposal-all-tests-sol62-20261130/g3-common-method-preflight-01/isolated-catalog.json
- 1482be485388758aa4ebc37ee8152a950ccc69ca444da2d24288ca8858c2ea35  /tmp/bigsmall-g3-source-IDgFt5/scripts/graduation/dynamic_vision.py
- d27f404c0cf66c9996bbf0cc4f4636575f47f96150847fa8a396127ddeda0f99  /tmp/bigsmall-g3-source-IDgFt5/scripts/graduation/perception_io.py
- e9ea9e7af72fca15b124083da4fa738d2b9c5ad12a419c07a14e762a62616162  /tmp/bigsmall-g3-source-IDgFt5/scripts/graduation/proposal_translated_cases.py
- c928bc6074fe9e0aa6df361663d93ba5b2e27829bbcad7b96ea60c8e29af43a0  cache/research/proposal-all-tests-sol62-20261130/g3-translated-method-development-01/assigned/P/truth/data.json
- ac2df71c0192d0e9a77d5b9f7c7dfdca86e10d3de6fc3567ce78a21da06ec94a  cache/research/proposal-all-tests-sol62-20261130/g3-translated-method-development-01/assigned/N/truth/data.json
