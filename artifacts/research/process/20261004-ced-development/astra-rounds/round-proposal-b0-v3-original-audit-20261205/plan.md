# B0 真实 v3 原始证据审计差距

## 基线和可证事实

证据提交 ac54986644cd7a5010084b5062556b482f15c1cb，当前产品416286920ece20bc7029e36eee42f25cef345a18；984583 claim 指向 88e516baeaaebbbc4786d4586d853c9b174af79f。984583 的 case 内既无 assignment.json/case-result.json，也无 context.json。两者都是入口先于 v2 _trace 的硬条件；旧函数尚未在本轮实跑。31个文件摘要、6采集、4目的区间、0动作跨度、781项backend操作/1562边界；UNBOUND、INCOMPLETE、UTC不可用。两条真实已接受命令均在步386：hold_current_joints、emergency_stop；0个技能。1个请求 TIMEOUT，只有 request.raw，缺响应不能宣称模型产生答复。267条 physical-evidence 是派生数据。

## 实际拒绝复现

新0700诊断根；源、证据只读，无网络、无设备、禁写原目录，不打印wire内容。两个隔离进程按历史归档树和当前树分别导入 _audit_ced_case；核 __file__/源码SHA并保留完整异常、发生的阶段和首个路径。调用 _audit_ced_case(case.absolute(), assignment, row, probe)，row 用该 worker/outcome.json、probe 用同次 worker/role-probe 报告；从实际登记哈希和原冻结启动源码恢复 assignment，仅在与 pilot_assignment_hash/content_digest 及外层 assignment_id 完整吻合时称真实入参。缺完整 assignment 时可用只读惰性 mapping 抛错哨兵证明首次文件读先于参数访问，清楚标注“路径探针、非完整审计调用”。不生成任何顶层所缺文件。第二证据链独立对照：逐行照原 _inside/read_json 直接读取 context.json，单列缺失；_trace 严格只认 rgbd.raw-episode.v2。不得把第二拒绝追记为首次失败。原始外层汇总来源不等价于正式 results 表。

## 逐项取证与判定

制作独立 matrix，每项列状态 VERIFIED/PARTIAL/ABSENT/CONFLICT、原路径、偏移或 JSON pointer、原字节SHA和独立重算方法。先重算 raw-artifacts 全31成员及 ledger，拒绝路径逃逸/链接/缺件，核正常 v3 verifier 返回的实际状态；6 raw frame 重建媒体/深度/有效/实例与来源、嵌套 reset capture 及额外显式采集按 acquisition ID 和 episode/state join，禁止强行将5个backend CAPTURE与6个acquisition一一配对。按 operation_id 配对386 PHYSICS、387 CONTROL、2 COMMAND、5 CAPTURE、1 RESET，核顺序与每步 pre/post 字段实际存在性；operation 边界本身只有 kind/phase/step等，不是 PHYSICS_POST 完整 state 或 ACTUATOR_PRE 实际向量。区分 step 前控制、积分后观察、同一步两条 SAFE_STOP 命令和后续积分。检查是否有真正 typed 物理/执行器逐行原件；若无，只能确认操作覆盖，不能由数量或派生证据倒推原向量。

## 指标与权属

逐项复核原 v2 的 reset/场景扰动、actuator控制/命令、评估起始、policy/role/period、帧关联、成本wire、实际终态、成功合取、实际wall。用原sample_physical_observation/evaluate_evidence重建仅在所需真实完整逐步状态可读时允许；否则267样本仅做步号连续性/已留指标/派生重算与源不足的区分。按 purpose/window、owner SQL job/attempt/lease、预算和 nonce、原始 adopted plan/hash/实际命令关联；读取SQLite只允许在验证源家庭hash后复制完整DB/WAL/SHM到新私有根。对 SAFE_STOP 和盾牌有状态/接纳顺序/终止后步数分别给证据；未记录的shield verdict不可从停机推断。取证分开HTTP发送/响应/解析/adoption/skill：重建请求图像与同帧消息（含序列化）、成本TIMEOUT及未采用；将四次名义成功与worker真实独立。原失败/未移动、工作区安全结论严格按原字段，不把两条保护命令写成0命令。

## 对照与候选

984562 原真实单例有外层 assignment.json 和 case 子目录的 case-result.json，独立检查来源绑定/响应/owner，行与文件位置不同不能拼接补984583。仅在能以原始登记证明身份时纳入其他985前缀案例，未定位不猜。G3 v4 COMPLETE 属不同协议/工作台/角色/分母，只作严格版本分派的异域负控，不补B0。候选仅新增私有 audit_b0_v3_originals.py/readback.py；schema精确分派、旧v2保持原函数逐项相同，v3必须运行完整原图 verifier和每一项旧审计语义，UNBOUND/INCOMPLETE、缺owner/关联/指标或未认证均拒签。覆盖报告与正式审计返回类型分开。不得“减掉一个reason”或用空默认。

## 验证及后续

先用真实原件出 RED 和两次独立冷读，按不同遍历次序得到相同矩阵；私有破坏副本负控含缺帧/错 SHA、错组/角色、重复或跨episode operation ID、PRE与POST移位、伪adopted、把timeout写成响应、删停机或加停后步，错版v4均拒绝。保留旧v2验证与负控。若生产需新本地原始来源，另轮先预登记当前实际版本、合法manifest/assignment/results发布、真实 owner/绑定、真实逐步PHYSICS_POST与ACTUATOR_PRE和独立终态、原时钟/故障/预算；本轮不产新试次，0付费、仿真动作及正式分母。

## 输入 SHA256

- 7d977bf5e51cd113ecff3fc9660eac2d9cee73d09825e918ba0acad039872ccf  cache/research/proposal-all-tests-sol62-20261130/plan-wait-sol62-worker-984583/worker/source/scripts/run_rgbd_pilot.py
- 494523dfc6995ab3c33565b1da615484b935e0ec4b01c64d13390d7ee84c410f  cache/research/proposal-all-tests-sol62-20261130/plan-wait-sol62-worker-984583/worker/source/src/cloud_edge_robot_arm/research/pilot_worker.py
- bc356e95951705e7a734431f0dfbf2a06a0aa0be310090c4fbcf328446913a99  cache/research/proposal-all-tests-sol62-20261130/plan-wait-sol62-worker-984583/worker/source/src/cloud_edge_robot_arm/research/freeze_evidence.py
- aba69e8815a9e4873b6cd5b1a8fffe1cdc8c3a5004b9f498559ea6a5cada9154  cache/research/proposal-all-tests-sol62-20261130/plan-wait-sol62-worker-984583/worker/source/src/cloud_edge_robot_arm/research/protocol_evidence.py
- 6aaeb0b482cab54d97468f28be281cb8f13788199d3140d9e0d0ddc0c8802096  cache/research/proposal-all-tests-sol62-20261130/plan-wait-sol62-worker-984583/worker/source/src/cloud_edge_robot_arm/research/raw_episode_v3.py
- a0b5891a70752400dcf0dea0cbe837476114148000b9eb345c27fe468860af50  cache/research/proposal-all-tests-sol62-20261130/plan-wait-sol62-worker-984583/worker/source/src/cloud_edge_robot_arm/simulation/mujoco/episode_evaluator.py
- 7d977bf5e51cd113ecff3fc9660eac2d9cee73d09825e918ba0acad039872ccf  /tmp/bigsmall-g3-v4-live.aWDESp/runtime/scripts/run_rgbd_pilot.py
- 494523dfc6995ab3c33565b1da615484b935e0ec4b01c64d13390d7ee84c410f  /tmp/bigsmall-g3-v4-live.aWDESp/runtime/src/cloud_edge_robot_arm/research/pilot_worker.py
- bc356e95951705e7a734431f0dfbf2a06a0aa0be310090c4fbcf328446913a99  /tmp/bigsmall-g3-v4-live.aWDESp/runtime/src/cloud_edge_robot_arm/research/freeze_evidence.py
- aba69e8815a9e4873b6cd5b1a8fffe1cdc8c3a5004b9f498559ea6a5cada9154  /tmp/bigsmall-g3-v4-live.aWDESp/runtime/src/cloud_edge_robot_arm/research/protocol_evidence.py
- 474edd2f17ab644565710beaadfd9e4fd6cfa519f7ce4762637fbbc42e496332  /tmp/bigsmall-g3-v4-live.aWDESp/runtime/src/cloud_edge_robot_arm/research/raw_episode_v3.py
- a0b5891a70752400dcf0dea0cbe837476114148000b9eb345c27fe468860af50  /tmp/bigsmall-g3-v4-live.aWDESp/runtime/src/cloud_edge_robot_arm/simulation/mujoco/episode_evaluator.py
- 8f6ba52c52ae912633291dd53c609c7931618b58abafdf06e864b6d79bb6c8c7  cache/research/proposal-all-tests-sol62-20261130/plan-wait-sol62-worker-984583/worker.claim.json
- dfb5a7477399dc2ac6abf3b625ec78e86160caf4188c445026af373c1a70f9c4  cache/research/proposal-all-tests-sol62-20261130/plan-wait-sol62-worker-984583/worker/outcome.json
- c19ac1accc8d93fed558e04dbe3aa6437a2fda90f467d294db48d11cd77aa0cf  cache/research/proposal-all-tests-sol62-20261130/plan-wait-sol62-worker-984583/worker/role-probe/role-probe-report.json
- 97a87706a236e1bd6e0353d6b91898b3ed500dcf1bb1a1141e9a9bcd2dcea474  cache/research/proposal-all-tests-sol62-20261130/plan-wait-sol62-worker-984583/archive-inventory.json
- 9a683d97ce545c46442a169b0ca93556b070d60455e0e351678b7d8cc41aae7d  cache/research/proposal-all-tests-sol62-20261130/plan-wait-sol62-worker-984583/worker/source-hashes.json
- d0fa03775f357108cf6cea90269c49492c248ee7bd8acc463ec2717213e74b83  cache/research/proposal-all-tests-sol62-20261130/plan-wait-sol62-worker-984583/worker/case/pilot-worker-source.json
- 94a9c202003fb03b0dc987f2b11ebbeffcb68abd94f30fc352c90c72e5e18f9b  cache/research/proposal-all-tests-sol62-20261130/plan-wait-sol62-worker-984583/worker/case/episode.json
- f4b50591db52c063d1f0b9c4d0cfe79caa24c7b002f079301fd8f1823c4dd34f  cache/research/proposal-all-tests-sol62-20261130/plan-wait-sol62-worker-984583/worker/case/physical-outcome.json
- 36a73993de4869c1b68b5a38ad1abe1bf2506554e09147d70b38b1f705cbf24c  cache/research/proposal-all-tests-sol62-20261130/plan-wait-sol62-worker-984583/worker/case/physical-evidence.json
- 7c046874da56181d2798a1b7810681411990ea9cf9a829909c5f77bba748b8a0  cache/research/proposal-all-tests-sol62-20261130/plan-wait-sol62-worker-984583/worker/case/policy.json
- 6ae948b77669ce92f67a30e5780f481da7e3f5518cd8f48ed592ce1abefd3a89  cache/research/proposal-all-tests-sol62-20261130/plan-wait-sol62-worker-984583/worker/case/commands.json
- 9596c2245ad38bcc4d9bac3968dca15faae66be7bc5c96f590f501990f9d4761  cache/research/proposal-all-tests-sol62-20261130/plan-wait-sol62-worker-984583/worker/case/costs.json
- 3f79550b299fa1692ec8a827b129bb74615b88262c159cfae4f4e21faca52ae6  cache/research/proposal-all-tests-sol62-20261130/plan-wait-sol62-worker-984583/worker/case/wire-index.json
- 9a835143450faa426680c5dc9f0d4fa7de1d9b73637b3632bc92b4e466405c8f  cache/research/proposal-all-tests-sol62-20261130/plan-wait-sol62-worker-984583/worker/case/wire/00000.request.raw
- 463de4fa51ded2b4fcf69ebd693d8649eb0f2abd6b8ba0a0ec50eb72862654b8  cache/research/proposal-all-tests-sol62-20261130/plan-wait-sol62-worker-984583/worker/case/raw_episode_v3/allocation-ledger.json
- 1b851e28239428db73e305c3dc36310ade1ae5999f807c5b91d014471d9a54f9  cache/research/proposal-all-tests-sol62-20261130/plan-wait-sol62-worker-984583/worker/case/raw_episode_v3/raw-artifacts.json
- c21353ecf6722d6f301790721e1348928cc7958af8cc9f4c19915d01dbbb750a  cache/research/proposal-all-tests-sol62-20261130/b0-g1-original-source-recovery-01/single-native-01/assignment.json
- a9cb664aa46f38351c0cd9ce95a410a48233a6b82cf6813087be47ad35c01e80  cache/research/proposal-all-tests-sol62-20261130/b0-g1-original-source-recovery-01/single-native-01/cases/dev-b0-native-984562::B0@5/case-result.json
- 2c548f76eb73a30810c193c45e26ebfc7cf2023167c31189ac9eb1c1122169e3  cache/research/proposal-all-tests-sol62-20261130/b0-g1-original-source-recovery-01/single-native-01/cases/dev-b0-native-984562::B0@5/raw_episode_v3/raw-artifacts.json
- 94de3db6fc8ed96fd34fc575acdfa5b469f59fb97ab3c97b7a05a8032ee8ad7b  cache/research/proposal-all-tests-sol62-20261130/g3-workbench-v4-live-sol62-20261205/readback/verified-a.json
