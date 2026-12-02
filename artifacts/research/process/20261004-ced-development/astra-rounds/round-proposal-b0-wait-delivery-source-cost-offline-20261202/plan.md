# B0 WAIT 结果交付与逐步源检查的离线对照

gpt-6.2-astra · 2026-12-02

## 只读基线与归因问题

f92bcaf89ee0b0ebe9045345afaa33a7b2ec9ce2 的两次冷读相同。真实唯一槽的 Sol 消息及10步模板、落点与深度已离线验证。原适配器返回时帧龄8.981971 s，超过5 s 窗口，但无在线证据证明已执行新鲜度校验。原库 bootstrap 1、原计划/监督/route 0；374个推进步从120到494，SAFE_STOP 本身0步；wait_sim_s 只记一个 dt。没有逐调用墙钟、请求线程实际入队时刻或首次异常底因。本轮只检验可出现的因果次序和独立软件夹具上的成本，不能归因原119.1956 s。

## 前置与范围

仅写开发诊断脚本、离线软件对照与派生数据。先核对 pins、历史封存源码与当前源码相等或记录差异，并确认实跑的 _local_mode、源表和角色清单。当前 closure SQLite 独占 CPU；在其终止/资源释放可核实前不启动任何测试、性能测量、数据库重放或模拟进程。本轮不改产品，不启动 MuJoCo/真实机器人/原 B0 worker，不执行技能或补采样本，不联网、不付费。原 DB 只读；合成测试使用独立临时库、有效真实系统壁钟/租约、原角色验证与新创建的正常软件 attempt。

## 对照 A：等待回调是否能在结果已就绪后阻止交付

直接调用冻结的 bounded_model_call 和 ExperimentClock，以进程内固定无副作用对象代替 provider，禁止网络连接和一切执行接口。用线程 Event/Barrier 控制时序，记录单调 ns 及线程 ID。通过仅包装原 Queue.put/get 的透传观察器在原 put 返回后、get 返回后置位；使用真正的队列、原超时、原取消与原信号量。合成 on_wait 中用受控事件短时阻塞，不伪造实际运行时。分别验证四格：正常立即完成；caller 已进入回调且保持阻塞时结果成功入队；get 已返回后最后一个 check 的回调阻塞；结果已可用但回调超过 deadline/抛源错误，调用拒绝交付。夹具线程控制不得占用同一回调必需的锁，使用独立守望线程、唯一 resource_key、每次最多3秒等待并完整 join。每格3个独立机会，不重试掩盖失败。比较条件为严格事件偏序：put_done < release_callback ≤ delivered（或 get_done < callback_enter < release ≤ delivered）；阻塞窗口无 delivered，超时/错误格未交付且正确异常。短延迟与大结果无关，真实时间下不足以强制调度次序则标 INVALID_FIXTURE。无阻塞基准先证明观察器本身不拦截返回。按 request_control.check 的实际顺序区分等待容量、启动前、queue.get 前后回调，不以 call() 返回替代成功入队。

## 对照 B：时钟增量的部分完成

独立使用原 ExperimentClock 和只计数的 advance(steps)，不使用机器人或模拟器。以真实单调钟等待明确定长，确保至少请求2个计数步；试验一记录全部完成并返回，试验二在记录首个数字步后抛哨兵异常，记录 advance_enter、requested、completed、exception、mapping。验收按逻辑断言：成功时新增 wait_sim_s 为全部请求步×dt；异常时局部 completed>0 而本次增量为0。不可据合成计数反算历史每个 WAIT 归属。与 A 分开验证后可做一次组合，凑不齐来源也不阻塞独立 A/B。

## 对照 C：逐步来源检查的实测成本

先以现存 test_visual_worker_runtime 的 SQLite 分支构建全新、尚在期限内的真实软件 job/lease/open-attempt/bootstrap/验证状态和无动作 RobotState，来源文件清单与旧槽按 SHA/字节数比较。内存仓库或测试缩小的源文件集不能代表原开销；如无法构成同种 source 模式，明确标软件夹具范围。不打开旧库重放完整历史。固定同一线程逐次执行原 VisualWorkerRuntime.check_active(robot_state)，每次保留真实 _read_lease、bootstrap、_validate_role_sources、verification_state、硬安全及真实期限检查；另在独立 fixture 上运行断开的计时空调用，估计计时底噪。用 perf_counter_ns/thread_time_ns 记录，子调用旁路透传计时，不缓存/跳过/替换检查。分开记录嵌套子调用的独占时长、调用次数、总时长与未归类余量，禁止把 inclusive 时间相加。一次未计入的初始化后，在两个独立新 fixture 交错测量原始与透传计时各12次，记录首个、P50、范围和原始序列；按本槽冻结物理 dt=1/240 s 对齐。以完整 check 每步耗时与4.1667 ms量级作比较；只有两个 fixture 的未包装测量中位数均超过 dt，且底噪中位数小于 dt/10，才可称该夹具这一环节单独超过1×实时的每步墙钟预算；未满足即报告未证实或夹具条件下不支持。以两次透传 fixture 的一致结果才标出最大子项；干扰或守卫自身耗时明显时只报结果与区间。不得将测量×374冒充原运行归因。总计时预算每fixture ≤30s，发现真实期限不足或 lease 失效则中止，绝不续租/展期以美化测量。

## 硬安全与负对照

使用单独合成 fixture 验证 estop/断连或碰撞、已释放租约、源摘要漂移均在真实检查处拒绝；如有到期用例，使用自然过期的短期诊断 lease 和真实 UTC，不篡改 B0 的5 s帧时限或120 s任务上限。所有对照均禁动作接口，记录真实软拒绝和零物理/硬件/HTTP。原 B0 陈旧帧保留为冻结证据，不更新时间戳或重录。此轮不提出跳过每步检查、调整 TTL、放行超时结果或减少安全核验。

## 验收与终止

每个检查单独交付 fixture、源码和运行环境哈希、事件序列/原始时长、退出码、触发过的函数/分母、差异与不可测边界。A 只判结果交付是否受同步 on_wait 阻滞，B 只判部分完成的记账边界，C 只判具体离线夹具的开销；三者均不能证明历史首次异常或造成原等待的全部原因。closure-07 大历史重放不进入实验或推理证据。完成后给出仍可区分的原因、下一项最小新增观测（若需要另立 Astra），原正式研究状态保持不变。

## 输入 SHA256

- `5e226fd42b2e4888fb9bffca35f862dd288fa2f14c35e57e8b014580ed01d94b`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-single-native-worker-timeout-readback-20261202/plan.json`
- `4ac9cd517c99cc82aaf3b62577329adcb2fdf0b77431b24686fd15c5405bbe3c`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-single-native-worker-timeout-readback-20261202/readback.py`
- `d6120062f8d5b45f91e805e69417962f04417b6c4212009840b47de79de6a9bb`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-single-native-worker-timeout-readback-20261202/readback.public.json`
- `65f17650b5bf6fd00e7c905031df856df2c5c16fb4078cf09f8c7e6bce6d1a7b`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-single-native-worker-timeout-readback-20261202/step-report.md`
- `afa2f8c3211c5f294c4e9c117bc8ee76506e10087160627100bc11b2c396beec`  `AGENTS.md`
- `c6d40cab43faced7fd5796ea0742a52e8988bd5f2b4777269d05237a17b0879c`  `cache/research/proposal-all-tests-sol62-20261130/b0-g1-original-source-recovery-01/single-native-01.independent.json`
- `a632ec779ba7cffdcd8f1a1c536f0eb32a781845aefc491c67da7cfbf8ed4295`  `cache/research/proposal-all-tests-sol62-20261130/b0-g1-original-source-recovery-01/single-native-01/source-hashes.json`
- `2e90d73b4d5f163ccb85265ce13a6b3fa10ec17b31b2d24974aa72b778fa9ecb`  `cache/research/proposal-all-tests-sol62-20261130/b0-g1-original-source-recovery-01/single-native-01/launch-sources.json`
- `fb281013753bcc2922a8f3a1fb1901ffead37f0351fea62f27510e3cb6d579ad`  `cache/research/proposal-all-tests-sol62-20261130/b0-g1-original-source-recovery-01/single-native-01/worker-runtime/pilot-run-aea8c791a27742ddaec6124894d0afd9/events.sqlite`
- `e0e9803206da248cebcd132b77c2b6e93c388799f33626b25f96809298760751`  `cache/research/proposal-all-tests-sol62-20261130/b0-g1-original-source-recovery-01/single-native-01/worker-runtime/pilot-run-aea8c791a27742ddaec6124894d0afd9/jobs.sqlite`
- `93e5540aae7158e03bffbb2b607d3a3748a82c43201c6d0550df24183bca4474`  `cache/research/proposal-all-tests-sol62-20261130/b0-g1-original-source-recovery-01/single-native-01/cases/dev-b0-native-984562::B0@5/episode.json`
- `bc2b00acd25112ce11a497fed6c41e5270e398c00837d969466f2818222dee21`  `cache/research/proposal-all-tests-sol62-20261130/b0-g1-original-source-recovery-01/single-native-01/cases/dev-b0-native-984562::B0@5/policy.json`
- `a22face8a429c88b430a2f23deeae0b2a1b28332a65e693d3de0d8d5ac6c8279`  `cache/research/proposal-all-tests-sol62-20261130/b0-g1-original-source-recovery-01/single-native-01/cases/dev-b0-native-984562::B0@5/pilot-worker-source.json`
- `8c798d07e91deb051c447458b619fc6cd3377385148efaa451ba524d4133c299`  `src/cloud_edge_robot_arm/vision/request_control.py`
- `7c1ad5a70c65b5b20be6552dc04fbfbb4ce4aa5ecb39bf965ceb23dab98ccb3c`  `src/cloud_edge_robot_arm/vision/worker_runtime.py`
- `69f2c1b7dabc0106697eb656bff67da331d4b5386433ae62b9f4f9ff094189f0`  `src/cloud_edge_robot_arm/vision/execution.py`
- `d6e6c7a42cc57a2ef0aa2e205c6499fe84244be53c8ca91241137265d2fc69dc`  `src/cloud_edge_robot_arm/vision/runtime_binding.py`
- `9ac9da7134054f9173a410f6ab6f63f0f346e85bb3f6e48ebd31a36d8904c134`  `src/cloud_edge_robot_arm/research/clock.py`
- `81dd1d02e4b264adba731eec07d6921042f933b795af4e68726e29f03b7ee3e2`  `src/cloud_edge_robot_arm/research/pilot_worker.py`
- `6e1ae6471e5d75c195057e1f8e1f90854b1efcfe21f21660bd0a7d75a6d21eb2`  `src/cloud_edge_robot_arm/simulation_runtime/sqlite_repository.py`
- `7d977bf5e51cd113ecff3fc9660eac2d9cee73d09825e918ba0acad039872ccf`  `scripts/run_rgbd_pilot.py`
- `8c798d07e91deb051c447458b619fc6cd3377385148efaa451ba524d4133c299`  `cache/research/proposal-all-tests-sol62-20261130/b0-g1-original-source-recovery-01/single-native-01/source/src/cloud_edge_robot_arm/vision/request_control.py`
- `7c1ad5a70c65b5b20be6552dc04fbfbb4ce4aa5ecb39bf965ceb23dab98ccb3c`  `cache/research/proposal-all-tests-sol62-20261130/b0-g1-original-source-recovery-01/single-native-01/source/src/cloud_edge_robot_arm/vision/worker_runtime.py`
- `69f2c1b7dabc0106697eb656bff67da331d4b5386433ae62b9f4f9ff094189f0`  `cache/research/proposal-all-tests-sol62-20261130/b0-g1-original-source-recovery-01/single-native-01/source/src/cloud_edge_robot_arm/vision/execution.py`
- `d6e6c7a42cc57a2ef0aa2e205c6499fe84244be53c8ca91241137265d2fc69dc`  `cache/research/proposal-all-tests-sol62-20261130/b0-g1-original-source-recovery-01/single-native-01/source/src/cloud_edge_robot_arm/vision/runtime_binding.py`
- `9ac9da7134054f9173a410f6ab6f63f0f346e85bb3f6e48ebd31a36d8904c134`  `cache/research/proposal-all-tests-sol62-20261130/b0-g1-original-source-recovery-01/single-native-01/source/src/cloud_edge_robot_arm/research/clock.py`
- `81dd1d02e4b264adba731eec07d6921042f933b795af4e68726e29f03b7ee3e2`  `cache/research/proposal-all-tests-sol62-20261130/b0-g1-original-source-recovery-01/single-native-01/source/src/cloud_edge_robot_arm/research/pilot_worker.py`
- `6e1ae6471e5d75c195057e1f8e1f90854b1efcfe21f21660bd0a7d75a6d21eb2`  `cache/research/proposal-all-tests-sol62-20261130/b0-g1-original-source-recovery-01/single-native-01/source/src/cloud_edge_robot_arm/simulation_runtime/sqlite_repository.py`
- `7d977bf5e51cd113ecff3fc9660eac2d9cee73d09825e918ba0acad039872ccf`  `cache/research/proposal-all-tests-sol62-20261130/b0-g1-original-source-recovery-01/single-native-01/source/scripts/run_rgbd_pilot.py`
- `e2c0e9db9aec5426997bd2c615f1838c7625452446e8400319cc266269987de7`  `tests/test_visual_worker_runtime.py`
- `40b665857bec2c07c74e2f789d2ad28319e561ef856870b13aa190ed85be8d4b`  `tests/test_ced_runtime_binding.py`
- `7f24e176fd4739287f1862cffce647642ca01c1c1eb7468fb4d32cc45f160bb8`  `tests/test_visual_owner_registration.py`
