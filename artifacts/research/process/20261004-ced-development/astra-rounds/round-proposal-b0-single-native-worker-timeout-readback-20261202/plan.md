# B0 单槽超时与来源失效的只读诊断计划

gpt-6.2-astra · 2026-12-02

## 已冻结机会与原始失败

唯一开发槽 dev-b0-native-984562::B0@5 已消耗。原始落稳120步/零命令复核通过。独立回读 single-native-01.independent.json 证实一个真实 attempt、可见心跳、TIMED_OUT/释放租约；外层 case-result 的 PILOT_RUNTIME_TimeoutError、episode 的 WORKER_RUNTIME_SOURCE_INVALID 和物理 failure 分属三个观察边界。375个物理样本、零技能动作，末态目标仍在原位置，目标区裕量 X −0.13456 m、Y −0.1440 m，检查范围内无安全违规。raw source consistency 为 INCOMPLETE。不得由无动作推断 Shield 曾实际拒绝。

## 传输事实

唯一 PLANNER 请求，request_id f7c0d3c908c34a359fa3784af3f801a6，原 ledger SETTLED/SUCCESS，应用发送31107 B/接收1086 B；gpt-6.2-sol 返回680输入+94输出=774 tokens，HTTP 发送入口至收到约4.868 s，ledger 时间戳差约4.916 s，provider_roundtrip_s=4.902718，network_s=0.032161。计时器定义不同，不能把它们相加作总耗时或推定纯推理时长。实际金额和纯推理为 null。无需重新验证或运行传输守卫。

## 诊断问题

验证回复是否满足该次原提示的结构与空间语义；定位回复到在线停止、worker终态和租约释放间最后一个被证明的边界。worker_call 在 ValueError/OSError/RuntimeError（包括某些子类）上统一映射为 WORKER_RUNTIME_SOURCE_INVALID，摘要本身不识别底层异常。根据现有资料，实际 wall 119.1956 s、WAIT 推进0.0041666667模拟秒、最终模拟时间2.05833 s；在线只各有一次 OBSERVATION/SAFE_STOP/SUPERVISION_SUMMARY。不得推断全部余下墙钟均由模型、历史重放或 DB 锁占用。

## 步骤一：模型约定

读取原 request/response 与 wire-index、ledger 及 transport 原始序列，按 request_id、SHA、字节、角色、序号与已结算状态逐项 join。比对系统提示的 normalized_1000、有效整数范围、规定十项技能及顺序、JSON-only、用户原文 Move the yellow block to the green region。回复给出 target [512,433]、目的地 [402,285]、yellow block、confidence 0.99、十项技能和 finish_reason stop。以归档的解析、坐标转换与原采集帧离线核验输入两图、色标、像素落点/深度有效性与目标区，按原果有的独立标注或目标几何判读；缺独立目标支持则写 UNKNOWN。只执行纯函数或独立只读解码，原程序未保存解析/落地/计划采纳回执时，派生检验须与当时在线事实分别列示。禁止新模型调用、伪造视觉决定或用置信度代理准确性。

## 步骤二：时序与 SQLite

先核对归档 source 与实际 launcher 绑定和独立回读 SHA。只读打开已关闭且无未合并 WAL 的 jobs.sqlite/events.sqlite，可用 immutable 读取；若发现 WAL，保全整套原件到新的私有副本按只读一致视图读取，禁止对原库 checkpoint。按 schema、run/job/lease/attempt/episode/request/frame 标识及原有事件顺序精确 join。只抽取本槽 simulation_jobs/job_events/job_leases/job_attempts、相关 publication confirmations、visual_supervision/bootstraps/verification_routes/original_plans、edge/audit/outbox、local publications，以及原 policy、episode、raw allocation ledger 的 WAIT/OBSERVATION/SAFE_STOP 与 continuous_motion、UTC/monotonic 映射。给出源时标、时域、不确定界与每表分母；同一秒未证明先后时列为偏序。独立检验 SIM 等待是否只走一步、heartbeat 有无间隙、当前开放 attempt/租约与 task 120 s 截止各自在什么时刻可用，明确实际最后成功操作与第一个记录失败的调用。列举 guard/heartbeat 失效、等待循环阻塞、持久化投影/重放和终结阶段截止等竞争解释及可区分证据。没有函数耗时、栈或锁记录的情形不能仅以表行数或全局负载确认因果。

## 步骤三：安全与源一致性

以当时归档的 pilot_worker、execution.worker_call、VisualWorkerRuntime 及 SQLite 状态转换源码逐条解释能产生各层错误的分支；标记 try/finally 与外层 TimeoutError 可能遮蔽原异常的条件，但仅以已存在的摘要/事件确认实际分支。独立对照 OBSERVATION/SAFE_STOP/SUPERVISION_SUMMARY、物理375样本、命令账本、原门可用证据、raw-artifacts.reasons 和 allocation-ledger 中 purpose、缺失行动/副本与 source consistency。记录无计划、无技能、无物理成功；不能把低层安全真值当作当时在线已接受资格。closure-07 的大历史重放仅列假设，须同一版本、同一调用栈及当前槽直接耗时/事件证据；closure-10 在独立运行，不使用其时序作该槽证据。

## 范围、验证和交付

仅允许轻量原件读取、只读 SQL 与离线解析/派生报告。禁止运行 MuJoCo、worker、产品测试或昂贵全历史重放；禁止变更产品、源数据库、历史输入、权限、TTL 或 timeout；零新增 API/付费、零动作、零复位或替补机会。校验现存所有引用哈希，原失败保留；输出逐源时间线、绑定/完整性及缺口表、各解释支持与反证、独立冷读摘要。可接受结论为有直接证据的根因，或明确的最窄可定位区间和所缺证据；不要求强选根因。正式 B0 480 分配仍未执行，开发结果与 formal acceptance 单列；任何修复或新增观测先立新的 Astra 计划。

## 输入 SHA256

- `afa2f8c3211c5f294c4e9c117bc8ee76506e10087160627100bc11b2c396beec`  `AGENTS.md`
- `4d3bafd13024b295cdcf1595ddac772bca5f413b4d3bbfdca1da748edba53a97`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-single-native-admission-20261202/plan.json`
- `6776daad38893ede5540f92b14b3d875a123788f78c055016ad3a40059001236`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-single-native-admission-20261202/run_single_native.py`
- `7446fb1af8f5a1695102662c845dfcc594b2b67f35b0bcc2953c0d8314805966`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-single-native-admission-20261202/read_single_native.py`
- `986761774ef931b39ed59baf03b314102836d2b2bc276a9bc1ade538db45745b`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-single-native-admission-20261202/sol-request-budget-candidate.py`
- `c6d40cab43faced7fd5796ea0742a52e8988bd5f2b4777269d05237a17b0879c`  `cache/research/proposal-all-tests-sol62-20261130/b0-g1-original-source-recovery-01/single-native-01.independent.json`
- `a632ec779ba7cffdcd8f1a1c536f0eb32a781845aefc491c67da7cfbf8ed4295`  `cache/research/proposal-all-tests-sol62-20261130/b0-g1-original-source-recovery-01/single-native-01/source-hashes.json`
- `da71144d803ce3fd2342175e6a30f01fc83e3d54f1c50fdc57bee79dbf1f2f17`  `cache/research/proposal-all-tests-sol62-20261130/b0-g1-original-source-recovery-01/single-native-01/started.json`
- `c21353ecf6722d6f301790721e1348928cc7958af8cc9f4c19915d01dbbb750a`  `cache/research/proposal-all-tests-sol62-20261130/b0-g1-original-source-recovery-01/single-native-01/assignment.json`
- `0bb7fa09c061006338c9d2fd38b9960ea1da151fd48262f7d4daa5684fec07a1`  `cache/research/proposal-all-tests-sol62-20261130/b0-g1-original-source-recovery-01/single-native-01/development-result.json`
- `68daa97eb154f00ac64f388e23794c09670e10e33dd431b0382572b2daa1ee62`  `cache/research/proposal-all-tests-sol62-20261130/b0-g1-original-source-recovery-01/single-native-01/transport-summary.json`
- `6251ecaf2adbf7fc5daf92a8f4d4a9138b14ff21b75a2cf3788310354fd98364`  `cache/research/proposal-all-tests-sol62-20261130/b0-g1-original-source-recovery-01/single-native-01/native-reset-recheck.json`
- `2e90d73b4d5f163ccb85265ce13a6b3fa10ec17b31b2d24974aa72b778fa9ecb`  `cache/research/proposal-all-tests-sol62-20261130/b0-g1-original-source-recovery-01/single-native-01/launch-sources.json`
- `cfa2bdb6cda4ef15f4caaa942db1406543f591bd9c781a72c5454ee18e0a6aa8`  `cache/research/proposal-all-tests-sol62-20261130/b0-g1-original-source-recovery-01/single-native-01/transport-checkpoints.jsonl`
- `bc2b00acd25112ce11a497fed6c41e5270e398c00837d969466f2818222dee21`  `cache/research/proposal-all-tests-sol62-20261130/b0-g1-original-source-recovery-01/single-native-01/cases/dev-b0-native-984562::B0@5/policy.json`
- `7db12f497b536a7c94dc4db4e7148a583f4d7a8921ee3cfb126712bf494815a3`  `cache/research/proposal-all-tests-sol62-20261130/b0-g1-original-source-recovery-01/single-native-01/cases/dev-b0-native-984562::B0@5/physical-outcome.json`
- `dace5449a35ca385caf3de440d70b702765ec9aad2613090bb77b869473b7124`  `cache/research/proposal-all-tests-sol62-20261130/b0-g1-original-source-recovery-01/single-native-01/cases/dev-b0-native-984562::B0@5/wire-index.json`
- `0b071a74e5948bc477fae30b7955a8d947275d6a0bd720da020380f66738f1f7`  `cache/research/proposal-all-tests-sol62-20261130/b0-g1-original-source-recovery-01/single-native-01/cases/dev-b0-native-984562::B0@5/perturbation.json`
- `a9cb664aa46f38351c0cd9ce95a410a48233a6b82cf6813087be47ad35c01e80`  `cache/research/proposal-all-tests-sol62-20261130/b0-g1-original-source-recovery-01/single-native-01/cases/dev-b0-native-984562::B0@5/case-result.json`
- `93e5540aae7158e03bffbb2b607d3a3748a82c43201c6d0550df24183bca4474`  `cache/research/proposal-all-tests-sol62-20261130/b0-g1-original-source-recovery-01/single-native-01/cases/dev-b0-native-984562::B0@5/episode.json`
- `5a3167f7df2c874e3fef6653d0b781deb6cc4a1cb034af4c195480f14fa5a92a`  `cache/research/proposal-all-tests-sol62-20261130/b0-g1-original-source-recovery-01/single-native-01/cases/dev-b0-native-984562::B0@5/physical-evidence.json`
- `a22face8a429c88b430a2f23deeae0b2a1b28332a65e693d3de0d8d5ac6c8279`  `cache/research/proposal-all-tests-sol62-20261130/b0-g1-original-source-recovery-01/single-native-01/cases/dev-b0-native-984562::B0@5/pilot-worker-source.json`
- `8aa7003ab7356f848c42f694aa3fcb80c8c6921a9c947e46ce12c47194e82fee`  `cache/research/proposal-all-tests-sol62-20261130/b0-g1-original-source-recovery-01/single-native-01/cases/dev-b0-native-984562::B0@5/costs.json`
- `409e920b85de7587e4b734cd4f2eebea2aff7db795abc5419b968076298cbd8c`  `cache/research/proposal-all-tests-sol62-20261130/b0-g1-original-source-recovery-01/single-native-01/cases/dev-b0-native-984562::B0@5/wire/00000.response.raw`
- `2ca015455f3c2fba37479559d96c5eaf117dd1ed7d7eabfde25c40dc4b7900ec`  `cache/research/proposal-all-tests-sol62-20261130/b0-g1-original-source-recovery-01/single-native-01/cases/dev-b0-native-984562::B0@5/wire/00000.request.raw`
- `2c548f76eb73a30810c193c45e26ebfc7cf2023167c31189ac9eb1c1122169e3`  `cache/research/proposal-all-tests-sol62-20261130/b0-g1-original-source-recovery-01/single-native-01/cases/dev-b0-native-984562::B0@5/raw_episode_v3/raw-artifacts.json`
- `ee61e3c430f26f13c842314114512450b35ade673b77fec07f7987e031a40041`  `cache/research/proposal-all-tests-sol62-20261130/b0-g1-original-source-recovery-01/single-native-01/cases/dev-b0-native-984562::B0@5/raw_episode_v3/allocation-ledger.json`
- `686fa37eb87790dcfacb0643a1b0dfb92847c087cc50f043586b2b011b4fc7bb`  `cache/research/proposal-all-tests-sol62-20261130/b0-g1-original-source-recovery-01/single-native-01/cases/dev-b0-native-984562::B0@5/raw-frames/00001/observation.json`
- `fb281013753bcc2922a8f3a1fb1901ffead37f0351fea62f27510e3cb6d579ad`  `cache/research/proposal-all-tests-sol62-20261130/b0-g1-original-source-recovery-01/single-native-01/worker-runtime/pilot-run-aea8c791a27742ddaec6124894d0afd9/events.sqlite`
- `e0e9803206da248cebcd132b77c2b6e93c388799f33626b25f96809298760751`  `cache/research/proposal-all-tests-sol62-20261130/b0-g1-original-source-recovery-01/single-native-01/worker-runtime/pilot-run-aea8c791a27742ddaec6124894d0afd9/jobs.sqlite`
- `7d977bf5e51cd113ecff3fc9660eac2d9cee73d09825e918ba0acad039872ccf`  `scripts/run_rgbd_pilot.py`
- `7d977bf5e51cd113ecff3fc9660eac2d9cee73d09825e918ba0acad039872ccf`  `cache/research/proposal-all-tests-sol62-20261130/b0-g1-original-source-recovery-01/single-native-01/source/scripts/run_rgbd_pilot.py`
- `69f2c1b7dabc0106697eb656bff67da331d4b5386433ae62b9f4f9ff094189f0`  `src/cloud_edge_robot_arm/vision/execution.py`
- `69f2c1b7dabc0106697eb656bff67da331d4b5386433ae62b9f4f9ff094189f0`  `cache/research/proposal-all-tests-sol62-20261130/b0-g1-original-source-recovery-01/single-native-01/source/src/cloud_edge_robot_arm/vision/execution.py`
- `7c1ad5a70c65b5b20be6552dc04fbfbb4ce4aa5ecb39bf965ceb23dab98ccb3c`  `src/cloud_edge_robot_arm/vision/worker_runtime.py`
- `7c1ad5a70c65b5b20be6552dc04fbfbb4ce4aa5ecb39bf965ceb23dab98ccb3c`  `cache/research/proposal-all-tests-sol62-20261130/b0-g1-original-source-recovery-01/single-native-01/source/src/cloud_edge_robot_arm/vision/worker_runtime.py`
- `5053232556f66f4e9f0eb85aa8c26ddfc8638a4cf05b2f104ee568ac55448977`  `src/cloud_edge_robot_arm/vision/planner.py`
- `5053232556f66f4e9f0eb85aa8c26ddfc8638a4cf05b2f104ee568ac55448977`  `cache/research/proposal-all-tests-sol62-20261130/b0-g1-original-source-recovery-01/single-native-01/source/src/cloud_edge_robot_arm/vision/planner.py`
- `f60868e4db77ac103d94d2b18b769612ae19b54bed60f79fbfe5a2846c5e30a3`  `src/cloud_edge_robot_arm/vision/messages.py`
- `f60868e4db77ac103d94d2b18b769612ae19b54bed60f79fbfe5a2846c5e30a3`  `cache/research/proposal-all-tests-sol62-20261130/b0-g1-original-source-recovery-01/single-native-01/source/src/cloud_edge_robot_arm/vision/messages.py`
- `81dd1d02e4b264adba731eec07d6921042f933b795af4e68726e29f03b7ee3e2`  `src/cloud_edge_robot_arm/research/pilot_worker.py`
- `81dd1d02e4b264adba731eec07d6921042f933b795af4e68726e29f03b7ee3e2`  `cache/research/proposal-all-tests-sol62-20261130/b0-g1-original-source-recovery-01/single-native-01/source/src/cloud_edge_robot_arm/research/pilot_worker.py`
- `64a92563c79f0ae04c07eec974213d28676518a062c08ccfde349afba840edd9`  `src/cloud_edge_robot_arm/research/cost_ledger.py`
- `64a92563c79f0ae04c07eec974213d28676518a062c08ccfde349afba840edd9`  `cache/research/proposal-all-tests-sol62-20261130/b0-g1-original-source-recovery-01/single-native-01/source/src/cloud_edge_robot_arm/research/cost_ledger.py`
- `6e1ae6471e5d75c195057e1f8e1f90854b1efcfe21f21660bd0a7d75a6d21eb2`  `src/cloud_edge_robot_arm/simulation_runtime/sqlite_repository.py`
- `6e1ae6471e5d75c195057e1f8e1f90854b1efcfe21f21660bd0a7d75a6d21eb2`  `cache/research/proposal-all-tests-sol62-20261130/b0-g1-original-source-recovery-01/single-native-01/source/src/cloud_edge_robot_arm/simulation_runtime/sqlite_repository.py`
