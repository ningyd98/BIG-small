# G3 真实机会的提交时采集、双门盲回放与独立评分

GPT-6.2 Astra · 667a715d0ee2199fba2910a1b17eb6538f05a0f3

## 来源选择与排除

先独立读回两份 t01-translated 真实 PRE，做开发 binder 样本，计新增物理机会0。其 capture_opportunity.admission 观察真实 registered 条件评估器对象身份，原 pre 保存 TaskContract、TaskStep、binding/original、RGBD+RobotState snapshot、capture_clock；guard 保存前后 UTC/monotonic、episode、frame、步和动作数量。两旧槽为 MOVE_ABOVE，历史 P 0.504360秒、B3 VALID/JOINT UNKNOWN、N 5.250071秒两门 INVALID，原独立物理标签分别 VALID/INVALID。均不得重新选例、计新重复或冒充 T8a。T8a _candidate 的固定 MOVE_TCP 是指定 assignment 对象、目标位姿、半径0.02m、timeout 8s、全步 raw reference arm；现场存在的上轮 manifest/候选为软件档。仅当其他历史档有同 episode 的正式动作签发源与真实 raw 才可升级来源。legacy 的同帧同候选可生成0.2/0.4秒合约的反例仍成立。

## append-only 生产接口

在 vision 的实际 native_action_contract 和真实门调用边界增加可选只写采集 sink，默认原路径不变。提案和 PRE 产生时冻结真实 TaskContract/TaskStep、原在线 action contract 精确字段及每一项校准/界限的出处、当前官方角色/代码/配置、candidate 的真实类型与完整参数/单位/源帧、当前 RGB-D payload/checksum 与适用校准、action 序号和 context。到门调用时传入一次读取的 aware UTC now 同时写入提交槽，并记 monotonic 及真实 sim step；所有原 TTL/回调按原时刻运行，禁止为记录延迟或重读时钟而改门。提交 append-only、原始工件 exclusive-create、tmp+原子发布与 SHA seal，分离 acquisition/staging/committed/stop 状态，失败留痕、缺项不回填。每次写入绑定 assignment、episode、task/plan/seq、capture、candidate/action、guard slot、source 权威与原文件摘要。证据写坏不能触发额外执行。

## 两种真实输入的边界

历史必须验证原代码/原 manifest 下 native_action_contract(snapshot,contract,step) 是否确定而唯一；历史只有 guard 前后≤100ms 区间，不能把 before_utc、中点或 guard 后的系统时间标为实际 commit。可对两端做单独敏感性对照并标明 bounded-time historical；跨TTL、合同截止、时钟漂移或缺 commit stamp 都不是精确时刻的正证据。回放 MOVE_ABOVE 用独立版本的 typed native-step candidate，完整保留原目标和参数、契约身份、校准/相机与命令；原 FixedMoveCandidate MOVE_TCP/v1 继续严格，禁止类型改名。若选 MOVE_TCP 必须是真正从相同在线命令得到的原任务、实际运动腿与原 T8a label 作用域相符；场景世界坐标不能充当视觉估计。两门共享同一候选全字段、原 action-contract hash 和盲输入 hash。

## 隔离、条件与评分

新实际开发 CLI 与 MOCK/正式模式互斥。收集端完整保存原 snapshot，方法端字段采用严格版本和 allowlist；视觉事实仅由 RGB-D 与冻结 OpenCV 来源得到。确需关节/TCP/夹爪等自身状态的 ConditionSpec，先列其读取的精确输入、权威、时间绑定与协议许可。不得从 truth、instance、render state、未来命令或 scorer 重构。若方法限定 RGB-D，不能把整份 RobotState 或 get_state 偷渡给 gate；只准输出以真实原授权字段可独立重算的条件输入，或按原 validator 缺失返回 UNKNOWN。若这样会改变原条件含义，拒绝此 v2 记录或并列独立开发契约，不能假装原生同契约等价。原 5s、本地安全控制、原 motion/error None 不变，不得为了得到 VALID 注入估算界。方法仅能访问独立 staging 内盲输入和受信代码；禁止读取物理、标签、路径或另一方法输出。分别冷启 B3/JOINT，封存后 scorer 独立读两个物理读回和 sealed raw，按机会身份及候选hash 1:1 join，保留 UNKNOWN/缺项及所有已分配槽。

## 实际开发执行样例

以 repo 根、绝对路径、全新私有目录执行。下列新脚本/选项是实现交付，然后才能运行。设置 ROUND=artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-native-blind-source-20261202，OLD=cache/research/proposal-all-tests-sol62-20261130/g3-translated-method-development-01，OUT=cache/research/proposal-all-tests-sol62-20261130/g3-native-blind-source-01。先 timeout 120 .venv/bin/python "$ROUND/bind_native.py" audit-history --source "$OLD/assigned" --out "$OUT/history"。实际归档有 exact commit 才可获 exact receipt；否则交付边界审计，并启动预先确定的单个新配对。实现 bind_native.py register/collect/readback 与脚本的 --blind-native-development；示例 timeout 180 .venv/bin/python "$ROUND/bind_native.py" collect --registration "$OUT/registration.json" --slot P --out "$OUT/P"，N 相同独立一次。P/N 都按同一固定初态模板、相同生成规则，方法之间必须逐机会完全同一候选，跨独立 reset 的原生 timestamp/随机ID照实记录。实际启动前新注册的具体验证从既有安全 translated 姿态族中按固定库顺序取首个未使用开发摆放，核对所有正式/开发排除、顶视、原可见 marker、控制器、reset/落稳、压力/传感及硬安全；无合格姿态不启动。P 即时，N 按原 5s+0.25 margin 在静止态等真实时钟后走相同请求，N 若过期必须零派发；不能强制 P 通过。单一 renderer 锁、CPU串行、每槽最多180s及原技能内部步上限，零云/硬件；预留至少原配对实际字节两倍作为存储预算，写前实算，超预算或后台独占即停。原始分配不可重用，禁止第三槽或取代失败。

## 终端与反证

示例 timeout 90 .venv/bin/python scripts/run_rgbd_gate_replay.py --blind-native-development --opportunities "$OUT/method-input/blind.json" --method B3 --output "$OUT/records-B3"；JOINT 用另一个只读进程与新目标。独立 scorer 以 sealed records 和受限物理原件生成开发评分，两次冷读摘要相同。先执行定向 replay/producer/binder 软件检查：错候选类型/命令序号/参数、错帧/episode/角色/clock、伪来源、场景 oracle 嵌入、截断的 seal、未提交/重复 slot、赋值 bounds、未知语义、软 fixture 冒充 native，各应拒绝或返回预定 UNKNOWN；测试双门输入字节一致、改变离线标签不影响结果，错误时无派发。开发验收记录实际 snapshot/双门/独立真值、耗时/所有分母、软件和原生分别报告。正式全2400、恢复200、INITIAL/FINAL及冻结的正式统计均不动，缺完整证据仍退出3。

## 输入 SHA256

- f563ef9468b31d2918cb8bb12a9e04c92986ab51f8d562d2c5cdab3833e23d8d  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-gate-source-integration-20261202/plan.json
- 916e59a02b3b0f58f41542750b9b6affc045fa86d2b12e675fd8f13e7716799e  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-gate-source-integration-20261202/step-report.md
- d2da87997390e2af845db1ad3a223c6c833c4d2eb828052ddc27d66ad763a30c  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-gate-source-integration-20261202/paired-software.public.json
- 64ee720086cdf5f4e48321d4c0f02f84aa500d7e980a7510ce3d5f76b687dd89  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-common-method-development-20261201/capture_opportunity.py
- c4c653deb95fafbbd7d213e2657c1a127519ad62e6e2b9d212da2156c6310aa3  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-common-method-development-20261201/blind_gate.py
- 4d546a6ef5f84959b893cc8f77d9569fd962142537293634e6995206ad4cbb72  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-common-method-development-20261201/join_opportunities.py
- 4120979e0cce5558526f8f4d0dcc5f831eb7eac8c983ec4a9e935837a420b3b4  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-translated-marker-pair-20261201/translated_pair.py
- e042570d1c398523125c1b5b4eb7fb7fe4475c372edd8fba7efe98b0b69787c6  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-translated-marker-pair-20261201/translated_readback.py
- c3738df5bc4f2f864124f13954466c16ce2c08f496a0569a10ed65a0794cd2a1  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-translated-marker-pair-20261201/verification.public.json
- a122df9e5e4edba513a96abeed46b3b1d9f3dff13a51df5d56cfd63388591edc  src/cloud_edge_robot_arm/vision/action_evidence.py
- 4e6716725253bb242165f9f08c45ef9a2cd4ab6fd0e0327f3c1434835eed0293  src/cloud_edge_robot_arm/edge/evidence/opportunities.py
- cb46973249c6bc122b45c33bdcf5ba92a3caa84682f174d9f3dff84f47dc3f39  src/cloud_edge_robot_arm/edge/evidence/conditions.py
- aba69e8815a9e4873b6cd5b1a8fffe1cdc8c3a5004b9f498559ea6a5cada9154  src/cloud_edge_robot_arm/research/protocol_evidence.py
- eaf4b2936b06f96bfa84b53ac713d7724f468fa3987a7596341cb947e16bfcd7  src/cloud_edge_robot_arm/research/protocol.py
- 02628e1ede876c6b04fc2940111436b35113eb9d19dffb7312af494713d87964  scripts/run_rgbd_gate_replay.py
- 82b304eb02a7c309bac758ad33c6c264553324aada335d158a8be957c418d1c8  tests/test_fixed_opportunity_replay.py
- 83295557aa114c8325f8d9c7eceade23dec69ab293ffa28510df9e616a6d2a2b  cache/research/proposal-all-tests-sol62-20261130/g3-translated-method-development-01/score.json
- ac97cc7063b945b6033684c8891dd9ad5f8a4884cbd33ccb4963829b909e82bd  cache/research/proposal-all-tests-sol62-20261130/g3-translated-method-development-01/P.argv
- a634e7a018fa201c5e51f49d4e81032e10143e70f4c37f39c6613c48561dcf0d  cache/research/proposal-all-tests-sol62-20261130/g3-translated-method-development-01/N.argv
- f8c5a9c031f989f55b81ec43cf53ef4397561fd3720ac29e79d4964f03ca8f29  artifacts/research/process/20261004-ced-development/t8a-module/review.md
- d7488e33d6551bfd0c4851bb874c95bcf57b23a07b68a73f599dd93a57b44148  cache/research/proposal-all-tests-sol62-20261130/g3-blind-gate-source-01/case/fixture-archive/raw/formal-0001/opportunity/candidate-actions.json
- e752e1d8588021e04597d2aa423822f3dd338cd9b90693f1c2a10f0dfc885ece  cache/research/proposal-all-tests-sol62-20261130/g3-translated-method-development-01/assigned/P/blind/input.json
- a2d0846480cc8bce798a0e6378141bf587258a860629034d7c4d4f88d15036bd  cache/research/proposal-all-tests-sol62-20261130/g3-translated-method-development-01/assigned/P/capture-seal.json
- c63d0af1ed9228f62eab9de48333211e7bfd02277c8b278cfb5f23c9a8110e45  cache/research/proposal-all-tests-sol62-20261130/g3-translated-method-development-01/assigned/P/native/acquisition-seal.json
- c928bc6074fe9e0aa6df361663d93ba5b2e27829bbcad7b96ea60c8e29af43a0  cache/research/proposal-all-tests-sol62-20261130/g3-translated-method-development-01/assigned/P/truth/data.json
- f19871e48f64828c921fefb2d87fcfb2e4de797a3335a73449f69032769c0b71  cache/research/proposal-all-tests-sol62-20261130/g3-translated-method-development-01/assigned/P/noise-seal.json
- 0dda8f08e9a27c3be0a21dafcc127e53b22f4d478058fec6a988093982d716b6  cache/research/proposal-all-tests-sol62-20261130/g3-translated-method-development-01/assigned/P/native/noise-witness.json
- d3e9a5e4af477da56bbfdb329e610a613a3f100042d251868d37ff633e97c8ec  cache/research/proposal-all-tests-sol62-20261130/g3-translated-method-development-01/assigned/N/blind/input.json
- e676b7460b119d5cfd9039b7c273c06b874c294e17d0bad8f495002be5cf416f  cache/research/proposal-all-tests-sol62-20261130/g3-translated-method-development-01/assigned/N/capture-seal.json
- 63967da5d991904e4130b63f56e1d32c9c91fd2d7eddbe3cf81e7015ef395832  cache/research/proposal-all-tests-sol62-20261130/g3-translated-method-development-01/assigned/N/native/acquisition-seal.json
- ac2df71c0192d0e9a77d5b9f7c7dfdca86e10d3de6fc3567ce78a21da06ec94a  cache/research/proposal-all-tests-sol62-20261130/g3-translated-method-development-01/assigned/N/truth/data.json
- 728adbba5e28f3d5da6f1660f686a68b9255a950ac055dd1355ea874284bc788  cache/research/proposal-all-tests-sol62-20261130/g3-translated-method-development-01/assigned/N/noise-seal.json
- ae8216e7e906d844fa54595f5bbc997b852e052f09b99064e023290fcf5d5f08  cache/research/proposal-all-tests-sol62-20261130/g3-translated-method-development-01/assigned/N/native/noise-witness.json
