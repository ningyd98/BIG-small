# B0 原生 WAIT 吞吐归因

## 实证与待证问题

无外呼历史控制为47.003997s/2299 WAIT步；候选20.541549s/987步（4.112500模拟秒），首次 caller 可见4.113294s，实际速率0.200204，仍不够1:1与本地5s。离线待提交rev3的1087598字节严格解析中位20.004/20.339ms；封闭1114067字节解析33.582/35.065ms，SQL约0.48–0.52ms。真实热点调用次数与缓存命中率均待查；不得乘离线单价作现场归因。

## 固定真实比较

实施前核对下列原件与候选；基线0f12dde88，交付若未稳定则核全源 SHA 后登记。以 native_ready_clock_candidate.py 派生私有只观察驱动，保留同候选真实 reserve_capture/complete_capture→reserve_plan/open claim、真实 SQLite、984587 相同冻结 assignment/seed/scene、回复字节及延时、120步 settle、EGL软件、两把宿主锁、断网及120s wall。独立诊断目录和真实新 lease，不冒作新独立样本。串行一对：A 无探针、B 同配方轻量探针，均正常完成或按原守卫终止。预注册首次同 rev3/PENDING PLAN WAIT 内连续前8个完整积分，按进入时状态、dt、operation序和观测匹配；逐案身份/真实时钟可不同，分别核对。保留每次完整 run 的所有批/有效步/末态与端到端时间；不得人为固定批长、停在第8步或用选段改整次分母。若需要认定热点，另一次反序 B/A，最多4次串行，任何未匹配区间独列。

## 计时层次

入口 bounded_model_call、clock._advance_and_record、_advance_wait_steps 分别记录包含时间，区分等待线程、首见、交付、批首尾、每步、最后传感更新。对真实 check_active/monitor_physics_state/assert_owned_plan_wait 内嵌调用使用同线程 perf_counter_ns 栈，父耗时扣直接子调用，不跨线程相加。叶分类为角色源逐文件验证、_read_lease及真实数据库打开/SQL；另计 bootstrap getter 实际SELECT、取行、同连接精确行命中、from_json/from_payload 严格解析、definition/to_payload 投影、verification_state/预算及未覆盖余量。隔离 native mj_step、apply_control/actuator、contacts、完整物理快照构造、detached recorder复制/回调、缓存相机及其余宿主开销。不把整个 backend.step 命名为纯物理；未能细分的调用按最小已知父级记录。不得重哈或再次解码仅为计时，记录次数、revision、对象字节数和真实执行路径，不篡改返回、异常或回调顺序。

## 判断门

记录 A/B 同状态区间逐步与每批的独占/包含耗时、次数、分布、总和及 residual，内存缓冲后写出。外层 elapsed 必须覆盖互斥分桶，不能为负或重复；比较 A 无探针的原生 wall/step 和 B，给出观察扰动。如两独立对的首要候选独占耗时不稳定、相对次要项的差值不超过实测探针扰动或剩余未分类可反转排名，则只报告诊断。每步目标4.167ms，公布即使拿掉整个已测候选的乐观剩余时间；不承诺单项达标。全程记录原100%步数与不足5秒/1:1的事实，保留异常或慢样本。

## 有条件的下一最小修复

若实际 SQL 行持续命中而耗时在 projection，优先只复用同次经真实验证的不可变投影；若反复 strict decode 主导，逐调用检查现有 _visual_bootstrap_locked(reuse_verified_read=True) 路径、列类型/精确字节/连接及 fresh SELECT，只有证明等价才在专用只读 getter 接入。仍在 role 校验后新读 bootstrap 以识别并发更改，原 claim 校验、revocation、全源读取、时限与硬安全不变。若主要在物理快照/观察，限同一步同一不可变源的重复纯转换；新积分、相机 pass 或回调一概不得省。源或 lease 为主则保留原重新打开/核验语义，不批准跨请求缓存。一次只立一个后继改动；本轮不实施优化。

## 负控、读回与停止

先用离线软件嵌套/异常检查计时器保留返回、异常、事件序和部分进度；真实临时 SQLite 独立 writer 修改同 revision 原行字节、列或定义、换源/撤租约、取消、到期等号、claim 被替换、硬停和迟回复均须原样拒绝零派发。后继候选须重复两读及并发更改对照，证明不同连接/新 revision 不沿用旧投影。两个隔离冷进程读同一终态副本，对原运行 raw elapsed、phase/步数、计时分桶、首次可见、两种时钟、零 provider/零技能与安全终态逐项重算；改步数、改原件摘要、重叠区间或缺失 callback 应拒。资格失败封存原件；整次无网络/硬件/正式槽，本轮计划未启动 MuJoCo。

## 输入 SHA256

- `1a73a6e23159a4873e4b536a05276e0be9e699e5abb1f2d72c08a9ed32bde837`  `cache/research/proposal-all-tests-sol62-20261130/b0-reply-delivery-20261205/archive-manifest.json`
- `3b320850fe04babfffea319da5f5d3cb899552e885e268eb5d3730c44d8536c0`  `cache/research/proposal-all-tests-sol62-20261130/b0-reply-delivery-20261205/native-read-a.json`
- `3b320850fe04babfffea319da5f5d3cb899552e885e268eb5d3730c44d8536c0`  `cache/research/proposal-all-tests-sol62-20261130/b0-reply-delivery-20261205/native-read-b.json`
- `4af989a4559117982c6fc0b94a25dffc575eb313787c645c9db78db89b3a72f2`  `cache/research/proposal-all-tests-sol62-20261130/b0-reply-delivery-20261205/pending-bootstrap-timing.json`
- `6c5391dd10a4d27093a797f4cd5b7c653dbfb42fd4fa0a7db971d01cfa5af856`  `cache/research/proposal-all-tests-sol62-20261130/b0-reply-delivery-20261205/closed-bootstrap-timing.json`
- `b78baa30770d7bd050ea967a3ab48b98cbc4453f84215a1cb50857bbb53d2759`  `cache/research/proposal-all-tests-sol62-20261130/b0-reply-delivery-20261205/native_ready_clock_candidate.py`
- `0a2cc542643b3eb20b9469bc83ad0ead79e4dd875171a777d3691bdc96f2ba02`  `cache/research/proposal-all-tests-sol62-20261130/b0-reply-delivery-20261205/read_native_timing.py`
- `2e242bf7384853e34d4f4b22228973900f20f19ed3853262a158116ee24cc942`  `cache/research/proposal-all-tests-sol62-20261130/b0-reply-delivery-20261205/native-candidate/timing.json`
- `c2c7ce1b307a15d7ea56fcfd17dfca512fd9a035038e123265602cd06fa5d4e1`  `cache/research/proposal-all-tests-sol62-20261130/b0-reply-delivery-20261205/native-control/timing.json`
- `d00b7b5e2a575a9f00b9cec9606a9f619d6f49bf5483b3e50733a0725473d7b8`  `cache/research/proposal-all-tests-sol62-20261130/b0-reply-delivery-20261205/ordered-final.xml`
- `88b339e227ccd7d3883e400343d8b929fcb5e53291a0aff93c925b262bd3dc07`  `/tmp/bigsmall-b0-reply-delivery.Lse2QZ/delivery/verification.public.json`
- `4cb78b6104565aac417c9d248a92869f563670dca6ca72a6141a4c3c6d2e071c`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-live-plan-delivery-admission-20261205/plan.json`
- `a311743beb405c8bf3ff406e48084ebc1754b388c6c7639ff00517753d36116b`  `/tmp/bigsmall-b0-reply-delivery.Lse2QZ/candidate/src/cloud_edge_robot_arm/vision/execution.py`
- `d63004c19340cfad782f65245a1ad4f745c37655e46e00c259315dfcc95b880e`  `/tmp/bigsmall-b0-reply-delivery.Lse2QZ/candidate/src/cloud_edge_robot_arm/vision/request_control.py`
- `f0157cd2b17835726677a5b4209a941267cc5748357bfdb7d6ee0b6f05590029`  `/tmp/bigsmall-b0-reply-delivery.Lse2QZ/candidate/src/cloud_edge_robot_arm/vision/worker_runtime.py`
- `de95ed7cdf6b960e00598cde4b4a157ba7276040cd9d60980b5348b063ff359b`  `/tmp/bigsmall-b0-reply-delivery.Lse2QZ/candidate/src/cloud_edge_robot_arm/vision/worker_owner.py`
- `7fa1542a444787f34341318fc98d2fa82f1d111ceca53608e0d23f4641b8428d`  `/tmp/bigsmall-b0-reply-delivery.Lse2QZ/candidate/src/cloud_edge_robot_arm/research/clock.py`
- `e766114f4242528575f83c4c23effeb377b3869ca258cd6b18cf7b613de77320`  `/tmp/bigsmall-b0-reply-delivery.Lse2QZ/candidate/src/cloud_edge_robot_arm/research/pilot_worker.py`
- `69cbfd55c37c9dfd675bd0ecbaf50d7b178c77f442cd8735ec59c5b1b2ce9c64`  `/tmp/bigsmall-b0-reply-delivery.Lse2QZ/candidate/src/cloud_edge_robot_arm/simulation/mujoco/backend.py`
- `3204ba036610ed3831a4b56493f6a4566346a7b9342cc366d38f24753f225526`  `/tmp/bigsmall-b0-reply-delivery.Lse2QZ/candidate/src/cloud_edge_robot_arm/repositories/event_autonomy/sqlite.py`
- `97f4f47d96beb1f64f9bb0be0182aa23069ba1ab0fed75f192ed87d6d5a52501`  `/tmp/bigsmall-b0-reply-delivery.Lse2QZ/candidate/src/cloud_edge_robot_arm/repositories/event_autonomy/visual_bootstrap.py`
- `716c8cdc18e1da9fe456d3d65cce23d374e0f38052b03aa9dc8f0b8324d05bf0`  `/tmp/bigsmall-b0-reply-delivery.Lse2QZ/candidate/src/cloud_edge_robot_arm/vision/raw_recorder_v3.py`
